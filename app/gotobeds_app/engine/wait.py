"""The player's wait: pass days until a named feast or event comes round, or on a morning the cart comes, the rest of the
morning until its afternoon. `run_wait` is the one place that says where a wait lands and which days pass; `apply` of a
`WaitFor` commits the state it enters, so the committed wait is the previewed one."""

from dataclasses import dataclass
from typing import Literal

from .calendar import DayFacts
from .day import ORDER, Slot
from .endings.after import frozen
from .errors import Refused
from .back_room.wall import holds_through
from .marsh.figure import passed
from .passing.dawn import dawn
from .passing.empty import passes
from .skip import stop_day
from .supply.comes import SOURCING_SLOT, comes_in
from .supply.source import sourceable
from .slots import day_facts, enter
from .standing.costs import walk_day
from .state import State, replace
from .content import Sourcing
from .counter import let_go, visits
from .counter.aside import calls_back
from .world import World


@dataclass(frozen=True)
class Due:
    """Something that falls due on a passing day: `kind` is `"commission"` (`ref` the visit id, `day` its due day) or
    `"ring"` (`ref` the ring id, `day` the last day it holds slack; it gives way as the next day begins)."""

    day: int
    kind: Literal["commission", "ring"]
    ref: str


@dataclass(frozen=True)
class WaitPreview:
    target: str
    days: tuple[DayFacts, ...]
    """Every day that passes, from the current day (whose remaining slots are given up) through the day before
    `arrives`, in order. Empty only for a wait that lands later today."""
    arrives: DayFacts
    """The day the wait ends on, at `slot`."""
    due: tuple[Due, ...]
    """What falls due on `days`, in day order: the ledger's commissions and the ones today's let-go beats open, then
    within a day the rings that give way after it. Empty once an ending is fixed: nothing falls due then."""
    passing: tuple[str, ...] = ()
    """The line ids for what rides along on played days and goes unseen as `days` pass (`marsh/figure.py`: `passed`)."""
    slot: Slot = Slot.MORNING
    """The slot it lands on: a later day's morning, or today's afternoon when the event's goods come then."""


def due_on(state: State, world: World, first: int, last: int) -> tuple[Due, ...]:
    """The open commissions with nothing set aside whose `due` is on days `first` to `last`, and the rings whose last day is, by day; within a
    day commissions in ledger order, then rings in wall order. None once an ending is fixed (`endings/after.py`)."""
    if frozen(state):
        return ()
    owed = [Due(o.due, "commission", o.visit) for o in state.ledger if not o.set_aside]
    rings = [Due(through, "ring", h.ring) for h in state.wall if (through := holds_through(world, h)) is not None]
    return tuple(d for d in sorted(owed + rings, key=lambda d: (d.day, d.kind != "commission")) if first <= d.day <= last)


def preview_wait(state: State, world: World, target: str) -> WaitPreview:
    """What `WaitFor(target)` would do from `state` (`run_wait`). Changes nothing."""
    return run_wait(state, world, target)[0]


def _brings(world: World, target: str) -> list[Sourcing]:
    return [s for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == target]


def _later_today(state: State, world: World, target: str) -> tuple[WaitPreview, State] | None:
    """The wait to this afternoon: `target` brings a sourcing whose supply comes this afternoon (`supply/comes.py`), the
    slot now is before it, and on the afternoon one of them is accepted and the slot does not pass on its own. Only the
    current slot's beats go; nothing falls due and no day passes. None otherwise."""
    brings = _brings(world, target)
    if ORDER.index(state.slot) >= ORDER.index(SOURCING_SLOT) or not any(comes_in(world, s, state.day, SOURCING_SLOT) for s in brings):
        return None
    landed = enter(let_go.let_go_slot(state, world), world, state.day, SOURCING_SLOT)
    if passes(landed, world) or not any(s in brings for s in sourceable(landed, world)):
        return None
    return WaitPreview(target, (), day_facts(state, world, state.day), (), (), SOURCING_SLOT), landed


def run_wait(state: State, world: World, target: str) -> tuple[WaitPreview, State]:
    """What `WaitFor(target)` would do from `state`, and the state it enters before its turn is counted. On a morning
    whose afternoon brings `target`'s goods and accepts one of its sourcings (`_later_today`), it lands this afternoon;
    otherwise on the morning of the next day after today `target` begins a run. Refused("unknown_target") when no feast or event has that id;
    Refused("no_such_day") when it does not begin a run within the next `SEARCH_DAYS` days; Refused("past_the_walk") when
    the last years are paid and it begins on the walk's day or after, which nothing but the walk reaches;
    Refused("played_day_between") when a played day, or a beat with nothing placed (`skip.py`, `stop_day`: Ebba's
    arrival at the back step, the walk's dawn; or a villager calling back for a remedy set aside, `counter/aside.py`),
    lies before the arrival; Refused("owed_between") when work promised and not set aside falls due today or on a day the
    wait would pass, so a wait never carries a promise past its day (a ring's slack, whose giving way is a choice, and
    a commission not yet diagnosed do not count); Refused("lands_empty") when the arrival morning is empty and would pass on its own (`passing/empty.py`), so the wait could not land where it says;
    Refused("no_sourcing_on_arrival") when `target` is an event that brings a sourcing (the carter) and none would be accepted on the arrival afternoon, so the wait could not land where the cart can be used.
    Changes nothing."""
    calendar = world.calendar
    if not calendar.knows(target):
        raise Refused("unknown_target")
    today = _later_today(state, world, target)
    if today is not None:
        return today
    arrival = calendar.next_start(state.day, target)
    if arrival is None:
        raise Refused("no_such_day")
    walk = walk_day(state, world)
    if walk is not None and arrival >= walk:
        raise Refused("past_the_walk")
    stop = stop_day(state, world)
    if visits.played_between(world, state.day, arrival) or (stop is not None and stop < arrival):
        raise Refused("played_day_between")
    gone = let_go.let_go_day(state, world)
    if any(o.set_aside and calls_back(gone, world, o.visit)[0] < arrival for o in gone.ledger):
        raise Refused("played_day_between")
    if any(o.promised and not o.set_aside and o.due < arrival for o in gone.ledger):
        raise Refused("owed_between")
    landed = dawn(enter(gone, world, arrival, Slot.MORNING), world)
    if passes(landed, world):
        raise Refused("lands_empty")
    brings = _brings(world, target)
    if brings and not any(s in brings for s in sourceable(replace(landed, slot=Slot.AFTERNOON), world)):
        raise Refused("no_sourcing_on_arrival")
    return WaitPreview(target, tuple(day_facts(state, world, d) for d in range(state.day, arrival)), day_facts(state, world, arrival),
                       due_on(gone, world, state.day, arrival - 1), passed(state, world, range(state.day + 1, arrival))), landed
