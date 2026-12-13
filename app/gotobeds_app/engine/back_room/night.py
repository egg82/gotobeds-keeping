"""The night's work in the back room (docs/decisions/days.md, "Time is spent, never raced" and
docs/decisions/workings.md, "What the workings cost, and why each cost bites"): a commission owed a threading
(`Open.works`) is done by threading its ring at night, which takes the whole night and costs the next keeping's price in
years.

`Thread(visit, charms)`: refusals, in order: `no_night_work` (no commission for `visit` is owed a threading),
`not_night` (it is not the night slot), then as a `Wait` of `NIGHT_WORK_HOURS` would be (`slot_closed`,
`not_enough_hours`), then the ring's own codes (`world.World`'s `Keeping.tie`; `slack` when the ring does not hold, so
the player tries again for nothing). When the ring holds: the night's hours are spent, one keeping is paid for at
`keeping_price` (`standing/costs.py`), a year more when the ring holds its side effect too (the side's outcome is the
result recorded, which `years_more` counts), the ring is renewed on the wall (`wall.py`), the commission leaves the ledger
recording the ring's `outcome` id as the visit's result, and the visit concludes as a hand-over does
(`counter/visits.py`, `concluded`: the patron's trust moves by what the promise met, and they pay what the reply
`pays`), and the term taken for it is paid (`counter/terms.py`).

`night_work(state, world)` lists every commission owed a threading, in ledger order, with what threading it would
cost and why `Thread` would be refused before the ring is read (None when it would be accepted given a ring that
holds). It is the listing the page offers, and what it shows is what `Thread` does."""

from dataclasses import dataclass
from typing import Literal

from ..commands import Thread
from ..day import SLOT_HOURS, Slot
from ..errors import Refused
from ..slots import spend
from ..standing.costs import SIDE_YEARS, keeping_price, pay_keeping
from ..state import Open, State, replace
from ..counter import terms
from ..counter.visits import concluded, visit_of
from ..world import World
from .wall import renew, ring_of, threading_of, tied_due
from ..endings.after import frozen

NIGHT_WORK_HOURS = SLOT_HOURS[Slot.NIGHT]
"""A threading takes the whole night: one working a night."""


def morning_spent_by(state: State) -> Literal["releasing", "stay_up"] | None:
    """What paid tomorrow morning's sleep tonight, or None while it is unspent: a night spends at most one morning."""
    if state.day + 1 not in state.slept:
        return None
    return "releasing" if (state.day, "releasing") in state.workings else "stay_up"


NightTaker = Literal["releasing", "forgetting", "calling_back", "keeping"]
NIGHT_TAKERS: tuple[NightTaker, ...] = ("releasing", "forgetting", "calling_back", "keeping")


def night_taken_by(state: State) -> NightTaker | None:
    """The working that last took tonight's hours (a threading or a renewal is a `"keeping"`), or None while none is done."""
    for day, kind in reversed(state.workings):
        if day != state.day:
            return None
        for taker in NIGHT_TAKERS:
            if kind == taker:
                return taker
    return None


@dataclass(frozen=True)
class NightWork:
    visit: str
    ring: str
    threading: str
    """The ring threading case to play."""
    due: int
    hours: int
    years: int
    """What tying it off costs: the next keeping's price."""
    years_side: int | None
    """What tying it off with its side effect costs, a year over `years`; None when its threading has no side effect."""
    refused: str | None
    """Why `Thread` would be refused before the ring is read, or None."""
    holds_till: int
    """The day the ring is due once tied tonight (`tied_due`): tight until then, whatever the ask named."""


def _owed_threading(state: State, visit: str) -> Open | None:
    return next((o for o in state.ledger if o.visit == visit and o.works is not None), None)


def spend_night(state: State, world: World) -> State:
    """`state` with the night's hours spent on one working: Refused `not_night` outside the night slot, then as a `Wait`
    of `NIGHT_WORK_HOURS` would be."""
    if state.slot is not Slot.NIGHT:
        raise Refused("not_night")
    return spend(state, world, NIGHT_WORK_HOURS)


def tie(state: State, world: World, ring_id: str, charms: tuple[str, ...]) -> tuple[str, State]:
    """The ring's `outcome` id and `state` once the ring holds and is tied off: one keeping paid for and the ring renewed
    on the wall. Refused with the ring's own codes (`slack` when it does not hold) before anything is paid."""
    ring = ring_of(world, ring_id)
    outcome = world.keepings[threading_of(world, ring_id)].tie(charms)
    return outcome, renew(pay_keeping(state), world, ring.id)


def _start(state: State, world: World, visit: str) -> tuple[Open, State]:
    """The commission and `state` with the night's hours spent, or Refused before the ring is read."""
    entry = _owed_threading(state, visit)
    if entry is None:
        raise Refused("no_night_work")
    return entry, spend_night(state, world)


def _refusal(state: State, world: World, visit: str) -> str | None:
    try:
        _start(state, world, visit)
    except Refused as refused:
        return refused.reason
    return None


def night_work(state: State, world: World) -> tuple[NightWork, ...]:
    if frozen(state):
        return ()
    return tuple(NightWork(o.visit, o.works, threading_of(world, o.works), o.due, NIGHT_WORK_HOURS, keeping_price(state),
                           _side_years(state, world, threading_of(world, o.works)), _refusal(state, world, o.visit),
                           tied_due(state, world, o.works))
                 for o in state.ledger if o.works is not None)


def _side_years(state: State, world: World, threading: str) -> int | None:
    return keeping_price(state) + SIDE_YEARS if world.keepings[threading].costs_more else None


def thread(state: State, world: World, command: Thread) -> State:
    entry, after = _start(state, world, command.visit)
    outcome, after = tie(after, world, entry.works or "", command.charms)
    visit = visit_of(world, entry.visit)
    if visit is not None and entry.outcome is not None:
        after = concluded(after, world, visit, visit.on_outcome[entry.outcome])
    after = terms.pay(after, world, entry)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, outcome)))
