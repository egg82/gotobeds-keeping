"""Routes to the endings (docs/decisions/trust.md, "Every way and ending has two routes"): each a schedule the steered
player (`steer.py`) plays from a new game, read from `routes.json`:

```
{"routes": [route, ...]}
route: {"to": ending id (the ending it is a route to), "name": text (says what sets it apart),
        "aims"?: [[visit id, state], ...] (each visit played into that state: one of its outcomes, "none", "left",
                 "declined", or "owed": promised and its work left undone, so the promise lapses),
        "best"?: [patron, ...] (each of their visits before the ending day served for the most trust, `trust.py`), "let_go"?: [patron, ...] (each of their visits let go),
        "let_go_every_visit"?: true (every visit of anyone let go), "harmless"?: true (no keeping, renewal, calling back
        or forgetting is ever worked), "works_late"?: true (each ring renewed only on the last night it holds, and each
        forgetting burnt only on its due night), "asks"?: [sourcing id, ...] (each asked for whenever it comes, `asking`)}
```

Aims come first, then `best`, then the let-go aims, and a visit takes the first aim naming it. A route reaching no
ending it names, or naming a visit or state the content does not have, is a failure of the floor, never skipped."""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    Burn, CallBack, Choose, Command, EndSlot, Refused, Renew, Serve, State, Thread, World, forget_work,
    holds_through, renewals,
)

from ..players import Player
from ..players.applied import applied
from ..players.declining import Declined, Why, promised_kind
from .placed import LET_GO, placed_days
from .steer import Aim, asking, once_per_state, steered
from .trust import trust_aims

ROUTES_FILE = Path(__file__).with_name("routes.json")
UNSERVED = ("none", "left", "declined")
"""States an aim may name beside a visit's outcomes that leave it unserved."""
OWED = "owed"
"""The state an aim may name for a promise made and broken."""
HARMFUL = (Thread, Renew, CallBack, Burn)
"""The workings a harmless route never does: a releasing undoes harm and is allowed."""


@dataclass(frozen=True)
class Route:
    to: str
    name: str
    aims: tuple[Aim, ...]
    harmless: bool = False
    best: tuple[str, ...] = ()
    """The patrons whose visits it serves for the most trust."""
    late: bool = False
    """It renews each ring only on the last night it holds, and burns each forgetting only on its due night."""
    asks: tuple[str, ...] = ()
    """The sourcings it asks for whenever they come."""


def _patron_visits(world: World, patrons: list[str], every: bool) -> tuple[Aim, ...]:
    """The let-go aim of each counter visit placed before the ending day, by one of `patrons` or, with `every`, anyone."""
    days, end = placed_days(world), _ending_day(world)
    return tuple((v.id, LET_GO[v.kind]) for v in world.content.visits
                 if v.kind in LET_GO and days.get(v.id, end) < end and (every or v.villager in patrons))


def _ending_day(world: World) -> int:
    endings = world.content.endings
    assert endings is not None, "routes need endings content"
    return endings.day


def _aims(world: World, data: dict[str, Any]) -> tuple[Aim, ...]:
    best = tuple(a for p in data.get("best", ()) for a in trust_aims(world, p, "close", _ending_day(world) - 1))
    let_go = _patron_visits(world, list(data.get("let_go", ())), bool(data.get("let_go_every_visit", False)))
    out: dict[str, str] = {}
    for beat, state in (*((str(b), str(s)) for b, s in data.get("aims", ())), *best, *let_go):
        out.setdefault(beat, state)
    return tuple(out.items())


def bad_aims(world: World, route: Route) -> list[str]:
    """Each aim of `route` naming a visit the content lacks, or a state that visit cannot stand in, and each sourcing it
    asks for that the content lacks."""
    visits, sourcing = {v.id: v for v in world.content.visits}, {s.id for s in world.content.sourcing}
    return [f"{b}:{s}" for b, s in route.aims
            if b not in visits or (s not in visits[b].on_outcome and s not in (*UNSERVED, OWED))] + \
        [f"asks:{s}" for s in route.asks if s not in sourcing]


def load_routes(world: World, path: Path = ROUTES_FILE) -> tuple[Route, ...]:
    data = json.loads(path.read_text())
    return tuple(Route(str(r["to"]), str(r["name"]), _aims(world, r), bool(r.get("harmless", False)),
                       tuple(str(p) for p in r.get("best", ())), bool(r.get("works_late", False)),
                       tuple(str(s) for s in r.get("asks", ())))
                 for r in data["routes"])


def missing(route: Route, beat: str, kind: str) -> Route:
    """`route` with `beat` let go, whatever it aimed it at."""
    aims = ((beat, LET_GO[kind]), *(a for a in route.aims if a[0] != beat))
    return Route(route.to, route.name, aims, route.harmless, route.best, route.late, route.asks)


def early(state: State, world: World, command: Command) -> bool:
    """`command` renews a ring that would still hold unrenewed tomorrow, or burns a forgetting not yet due tonight."""
    if isinstance(command, Burn):
        last = next((b.due for b in forget_work(state, world) if b.visit == command.visit), None)
    else:
        last = isinstance(command, Renew) and next((holds_through(world, h) for h in state.wall if h.ring == command.ring), None)
    return isinstance(last, int) and state.day < last


def on_its_last_night(state: State, world: World, command: Command) -> Command:
    """`command`, or in place of a working `early` holds back, a renewal on its ring's last night, else ending the slot."""
    if not early(state, world, command):
        return command
    due = (Renew(r.ring) for r in renewals(state, world) if r.refused is None and not early(state, world, Renew(r.ring)))
    return next(due, EndSlot())


def night_work_kind(state: State, world: World, command: Serve | Choose) -> str | None:
    """The kind of promise (`"works"`, `"calls"` or `"forgets"`) `command` makes when it serves or picks for a visit an
    answer that leaves it owed a keeping, a calling back or a forgetting; None when it makes none."""
    try:
        after = applied(state, command, world)
    except Refused:
        return None
    kind = promised_kind(state, after, command.visit)
    return kind if kind in ("works", "calls", "forgets") else None


def route_player(route: Route) -> Player:
    """The steered player for `route`'s aims; on a harmless route it declines in place of promising night work
    (`night_work_kind`, for `Why.NIGHT_WORK`), and ends the slot in place of a harmful working, and
    of a renewal before the ring's last night or a forgetting before its due night on a route that works late, and asks
    for each sourcing the route `asks` whenever it comes."""
    player = steered(route.aims)
    for sourcing in route.asks:
        player = asking(player, sourcing)
    if not (route.harmless or route.late):
        return once_per_state(player)

    def held(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        if route.harmless and isinstance(command, Serve | Choose) and (kind := night_work_kind(state, world, command)):
            return Declined(command.visit, Why.NIGHT_WORK, kind)
        if route.harmless and isinstance(command, HARMFUL):
            return EndSlot()
        return on_its_last_night(state, world, command) if route.late else command

    return once_per_state(held)
