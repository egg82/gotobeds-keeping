"""Each patron's way back to Ebba, one page of her notes (docs/systems.md, "Patrons"; docs/decisions.md, "A way's page
shows when it can no longer be finished"). Derived from the save, never stored.

A way's page is the grimoire entries `about` that patron's way, in data order: those with no `learned` are Ebba's own,
on the page from the start; each other is a piece the shopkeeper writes in as the patron is served, written once like
any grimoire entry (`standing/known.py`). The piece marked `finishes` finishes the way when it is written. Progress is
the pieces written out of those still to write.

`reach` says whether the way can still be finished, from `passing/reach.py`'s upper bound on its finishing piece's
`when`: "closed" is always true. While it is open, its last chance is the visit on the calendar (`on_calendar`),
earliest deadline first, without which it could not be finished, and its date the latest day, no later than that
deadline (a visit on the ledger's due day, one still to come's placed day plus `due_in_days`), on which serving it still
lets the piece's `when` hold: the same bound, with the visit settling no earlier than that day. A visit the calendar
does not show yet is never named: the notes never know more than the calendar does (design ruling on #93). A way whose page has no finishing piece yet has no reach (None): it is unknown, never guessed.
The API, the page and the simulator all read this one function."""

from dataclasses import dataclass

from ..content import When
from ..counter.order import counter
from ..day import ORDER, Slot
from ..make import COUNTER_SLOTS
from ..passing.reach import here, placed_at, possible, to_come
from ..passing.beat_state import holds, standing
from ..supply.schedule import WEEK_DAYS
from ..state import State
from ..world import World
from .pages import finishing_piece as _finish


@dataclass(frozen=True)
class Reach:
    finished: bool
    open: bool
    """It can still be finished (True once finished)."""
    risk: str | None = None
    """The visit on the calendar whose settling unserved would close it, earliest deadline first; None when no single
    one would, or none the calendar shows yet."""
    by: int | None = None
    """The last day on which serving `risk` still keeps the way open, counting what waits on its result."""
    slot: Slot | None = None
    """The last slot of that day in which serving `risk` still keeps it open; None when the whole day does."""


def on_calendar(state: State, world: World, visit: str) -> bool:
    """`visit` is on the calendar now: pinned on the ledger, or still to come on a day the calendar shows (today and
    the `WEEK_DAYS` from it) while its `when` holds, as the calendar expects visitors; or still to come later in this
    slot, with another beat at the counter now and its `when` able to hold by then, since serving or letting go that
    beat can lift what it waits on."""
    if any(o.visit == visit for o in state.ledger):
        return True
    at = to_come(state, world, visit)
    v = world.content.visit_by_id.get(visit)
    if v is None or at is None or at[0] >= state.day + WEEK_DAYS:
        return False
    return holds(state, world, v.when) or (at[:2] == here(state)[:2] and counter(state, world) not in (None, visit)
                                           and possible(state, world, v.when, before=at))


def _pending(state: State, world: World) -> list[tuple[int, str]]:
    """(deadline, visit) for every visit on the calendar that could still settle unserved, earliest first: a commission
    with a remedy set aside never lapses (`counter/aside.py`), so it is no one's last chance."""
    out = [(o.due, o.visit) for o in state.ledger if not o.set_aside]
    for v in world.content.visits:
        if standing(state, v.id) == "unmet" and on_calendar(state, world, v.id):
            day = (placed_at(world, v.id) or (state.day, 0))[0]
            out.append((day + (v.due_in_days or 0), v.id))
    return sorted(out)


def reach(state: State, world: World, patron: str, last_chance: bool = True) -> Reach | None:
    """Whether `patron`'s way is finished, can still be, and its last chance (left None when not `last_chance`, which a
    reader asking only open or closed skips); None with no finishing piece."""
    end = _finish(world, patron)
    if end is None or not isinstance(end.learned, When):
        return None
    if any(x == end.id for x, _ in state.learned):
        return Reach(finished=True, open=True)
    if not possible(state, world, end.learned):
        return Reach(finished=False, open=False)
    for due, visit in _pending(state, world) if last_chance else ():
        if not possible(state, world, end.learned, gone=frozenset({visit})):
            day, slot = _last_day(state, world, end.learned, visit, due)
            return Reach(finished=False, open=True, risk=visit, by=day, slot=slot)
    return Reach(finished=False, open=True)


def _last_day(state: State, world: World, when: When, visit: str, due: int) -> tuple[int, Slot | None]:
    """The latest day up to `due` on which serving `visit` still lets `when` hold, and the last slot of it that does (None
    when the day's last slot does); when no day does, the first day it can be served, since serving it from now on is
    what `possible` without `late` allows."""
    first = max(state.day, (placed_at(world, visit) or (state.day, 0))[0])
    for d in range(due, first - 1, -1):
        if possible(state, world, when, late=(visit, (d, 0, 0))):
            ends = [i for i, slot in enumerate(ORDER) if slot in COUNTER_SLOTS
                    and possible(state, world, when, late=(visit, (d, i, 0)))]
            return d, None if ORDER.index(COUNTER_SLOTS[-1]) in ends else ORDER[ends[-1]]
    return first, None
