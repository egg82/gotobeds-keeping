"""The player's wait: pass days until a named feast or event comes round. `preview_wait` is the one place that says
which days pass; `apply` of a `WaitFor` takes its landing day from it, so the committed wait is the previewed one."""

from dataclasses import dataclass

from .calendar import DayFacts
from .day import Slot
from .errors import Refused
from .passing.empty import passes
from .slots import enter
from .state import State
from .counter import visits
from .world import World


@dataclass(frozen=True)
class Due:
    """Something that falls due on a passing day: `kind` is `"commission"`, `ref` the visit id."""

    day: int
    kind: str
    ref: str


@dataclass(frozen=True)
class WaitPreview:
    target: str
    days: tuple[DayFacts, ...]
    """Every day that passes, from the current day (whose remaining slots are given up) through the day before
    `arrives`, in order. Never empty."""
    arrives: DayFacts
    """The day the wait ends on, at its morning."""
    due: tuple[Due, ...]
    """What falls due on `days`, in day order: the ledger's commissions and the ones today's let-go beats open."""


def due_on(state: State, first: int, last: int) -> tuple[Due, ...]:
    """The open commissions whose `due` is on days `first` to `last`, by day, ledger order within a day."""
    return tuple(Due(o.due, "commission", o.visit) for o in sorted(state.ledger, key=lambda o: o.due) if first <= o.due <= last)


def preview_wait(state: State, world: World, target: str) -> WaitPreview:
    """What `WaitFor(target)` would do from `state`. Refused("unknown_target") when no feast or event has that id;
    Refused("no_such_day") when it does not begin a run within the next `SEARCH_DAYS` days;
    Refused("played_day_between") when a played day lies before the arrival; Refused("lands_empty") when the arrival
    morning is empty and would pass on its own (`passing/empty.py`), so the wait could not land where it says.
    Changes nothing."""
    calendar = world.calendar
    if not calendar.knows(target):
        raise Refused("unknown_target")
    arrival = calendar.next_start(state.day, target)
    if arrival is None:
        raise Refused("no_such_day")
    if visits.played_between(world, state.day, arrival):
        raise Refused("played_day_between")
    gone = visits.let_go_day(state, world)
    if passes(visits.expire(enter(gone, calendar, arrival, Slot.MORNING), world), world):
        raise Refused("lands_empty")
    return WaitPreview(target, tuple(calendar.facts(d) for d in range(state.day, arrival)), calendar.facts(arrival),
                       due_on(gone, state.day, arrival - 1))
