"""The player's wait: pass days until a named feast or event comes round. `preview_wait` is the one place that says
which days pass; `apply` of a `WaitFor` takes its landing day from it, so the committed wait is the previewed one."""

from dataclasses import dataclass
from typing import Literal

from .calendar import DayFacts
from .day import Slot
from .endings.after import frozen
from .errors import Refused
from .back_room.wall import holds_through
from .marsh.figure import passed
from .passing.dawn import dawn
from .passing.empty import passes
from .passing.kept import Kept
from .skip import stop_day
from .slots import day_facts, enter
from .standing.costs import walk_day
from .state import State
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
    `arrives`, in order. Never empty."""
    arrives: DayFacts
    """The day the wait ends on, at its morning."""
    due: tuple[Due, ...]
    """What falls due on `days`, in day order: the ledger's commissions and the ones today's let-go beats open, then
    within a day the rings that give way after it. Empty once an ending is fixed: nothing falls due then."""
    passing: tuple[str, ...] = ()
    """The line ids for what rides along on played days and goes unseen as `days` pass (`marsh/figure.py`: `passed`)."""


def due_on(state: State, world: World, first: int, last: int) -> tuple[Due, ...]:
    """The open commissions with nothing set aside whose `due` is on days `first` to `last`, and the rings whose last day is, by day; within a
    day commissions in ledger order, then rings in wall order. None once an ending is fixed (`endings/after.py`)."""
    if frozen(state):
        return ()
    owed = [Due(o.due, "commission", o.visit) for o in state.ledger if not o.set_aside]
    rings = [Due(through, "ring", h.ring) for h in state.wall if (through := holds_through(world, h)) is not None]
    return tuple(d for d in sorted(owed + rings, key=lambda d: (d.day, d.kind != "commission")) if first <= d.day <= last)


_previews = Kept[str, WaitPreview | tuple[str, str | None]]()


def preview_wait(state: State, world: World, target: str) -> WaitPreview:
    """What `WaitFor(target)` would do from `state`. Refused("unknown_target") when no feast or event has that id;
    Refused("no_such_day") when it does not begin a run within the next `SEARCH_DAYS` days; Refused("past_the_walk") when
    the last years are paid and it begins on the walk's day or after, which nothing but the walk reaches;
    Refused("played_day_between") when a played day, or a beat with nothing placed (`skip.py`, `stop_day`: Ebba's
    arrival at the back step, the walk's dawn; or a villager calling back for a remedy set aside, `counter/aside.py`),
    lies before the arrival; Refused("owed_between") when work promised and not set aside falls due today or on a day the
    wait would pass, so a wait never carries a promise past its day (a ring's slack, whose giving way is a choice, and
    a commission not yet diagnosed do not count); Refused("lands_empty") when the arrival morning is empty and would pass on its own (`passing/empty.py`), so the wait could not land where it says.
    Changes nothing. Kept per state and target, a refusal too: the listing of every wait and the command after it ask
    the same one."""
    kept = _previews.of(state, world)
    if target not in kept:
        try:
            kept[target] = _preview_wait(state, world, target)
        except Refused as refused:
            kept[target] = (refused.reason, refused.line)
    found = kept[target]
    if isinstance(found, tuple):
        raise Refused(*found)
    return found


def _preview_wait(state: State, world: World, target: str) -> WaitPreview:
    calendar = world.calendar
    if not calendar.knows(target):
        raise Refused("unknown_target")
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
    if passes(dawn(enter(gone, world, arrival, Slot.MORNING), world), world):
        raise Refused("lands_empty")
    return WaitPreview(target, tuple(day_facts(state, world, d) for d in range(state.day, arrival)), day_facts(state, world, arrival),
                       due_on(gone, world, state.day, arrival - 1), passed(state, world, range(state.day + 1, arrival)))
