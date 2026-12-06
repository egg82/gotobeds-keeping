"""The load-time check that every forgetting can be paid for before it lapses (`afford_held.json` beside it holds the cases
that cannot yet, each with the issue that brings it in reach).

A forgetting costs a memory per herb it burns, and a memory is a recipe the shopkeeper has made (`engine/standing/costs.py`).
`recipes_offered(world, day)` is what a player on no patron's route can have made by `day`: each recipe known by then
that makes something (no kept input, `engine.stopped`) and whose every input is offered (`engine.offered`: the herb bed,
a calendar event or an ungated trade visit, never a patron's terms) on some day up to it.

The due day is the visit's placed day plus its `due_in_days`. A case is payable when its fewest-memories plan
(`forget.fewest_memories`) burns no more herbs than `recipes_offered` on the due day, some day slot (morning or afternoon,
for the first make) is open on or after the first day (the visit's or later) that many recipes are offered, and some night
is open on or after that slot; both on or before the due day. Open is the calendar's closings that hold in every ending.
The check assumes Assessor level 0: a night the Assessor seals is work the player loses.

`check_affordable(content, calendar, forgettings)`, per visit reply naming a forgetting case, the visit placed on a played
day: `unaffordable` at `visits[i].on_outcome.<k>.forgets`, detail `<fewest>><recipes>` when the recipes offered by the due
day fall short, or `no_slot:<due>` when they are offered but no open day slot and night follow, for a case that is not
held; and `held_affordable` there, detail `<fewest><=<recipes>`, for a held case that is payable (its line goes). A held
line naming a case this content does not reach is not checked."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Calendar, Content, Slot, World, offered, stopped
from ...minigames import forget
from ..problem import Problem

HELD_FILE = Path(__file__).with_name("afford_held.json")


@cache
def shipped_held() -> dict[str, Any]:
    return json.loads(HELD_FILE.read_text(encoding="utf-8"))


def recipes_offered(world: World, day: int) -> tuple[str, ...]:
    """The ids of the recipes a player on no patron's route can have made by `day`, in content order."""
    first: dict[str, int | None] = {}

    def by(item: str) -> bool:
        if item not in first:
            first[item] = next((d for d in range(1, day + 1) if offered(world, item, d)), None)
        return first[item] is not None

    return tuple(r.id for r in world.content.recipes
                 if r.known_day <= day and not stopped(world, r) and all(by(x) for x, _ in r.inputs))


def _open_from(calendar: Calendar, day: int, due: int, slots: tuple[Slot, ...], after: Slot | None = None) -> tuple[int, Slot] | None:
    """The first open slot of `slots` from `day` through `due`, skipping on `day` the slots up to `after`."""
    order = list(Slot)
    return next(((d, s) for d in range(day, due + 1) for s in slots if not calendar.is_closed(d, s)
                 and (d > day or after is None or order.index(s) >= order.index(after))), None)


def shortfall(world: World, day: int, due: int, fewest: int) -> str | None:
    """Why a burn of `fewest` memories cannot be paid for by a player asked on `day` and due on `due`; None when it can."""
    offered_by = {d: len(recipes_offered(world, d)) for d in range(day, due + 1)}
    ready = next((d for d in range(day, due + 1) if offered_by[d] >= fewest), None)
    if ready is None:
        return f"{fewest}>{offered_by[due]}"
    make = _open_from(world.calendar, ready, due, (Slot.MORNING, Slot.AFTERNOON))
    if make is None or _open_from(world.calendar, make[0], due, (Slot.NIGHT,), make[1]) is None:
        return f"no_slot:{due}"
    return None


def _placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def _problems(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
              held: frozenset[str]) -> Iterator[Problem]:
    world, placed = World(calendar, content), _placed_days(content)
    for i, v in enumerate(content.visits):
        day = placed.get(v.id)
        for k, reply in v.on_outcome.items():
            case = forgettings.get(reply.forgets or "")
            if day is None or case is None:
                continue
            fewest = forget.fewest_memories(case) or 0
            due = day + (v.due_in_days or 0)
            short = shortfall(world, day, due, fewest)
            where = f"visits[{i}].on_outcome.{k}.forgets"
            if short is not None and reply.forgets not in held:
                yield Problem(where, "unaffordable", (short,))
            elif short is None and reply.forgets in held:
                yield Problem(where, "held_affordable", (f"{fewest}<={len(recipes_offered(world, due))}",))


def check_affordable(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
                     data: Mapping[str, Any] | None = None) -> tuple[Problem, ...]:
    """Every problem (module docstring), in visit then reply order; `data` stands in for `afford_held.json`."""
    law = shipped_held() if data is None else data
    return tuple(_problems(content, calendar, forgettings, frozenset(h["case"] for h in law["held"])))
