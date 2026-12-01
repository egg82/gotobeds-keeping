"""Each patron's way back to Ebba, one page of her notes (docs/systems.md, "Patrons"; docs/decisions.md, "A way's page
shows when it can no longer be finished"). Derived from the save, never stored.

A way's page is the grimoire entries `about` that patron's way, in data order: those with no `learned` are Ebba's own,
on the page from the start; each other is a piece the shopkeeper writes in as the patron is served, written once like
any grimoire entry (`standing/known.py`). The piece marked `finishes` finishes the way when it is written. Progress is
the pieces written out of those still to write.

`reach` says whether the way can still be finished, from `passing/reach.py`'s upper bound on its finishing piece's
`when`: "closed" is always true. While it is open, its last chance is the visit on the calendar (`on_calendar`),
earliest deadline first, without which it could not be finished: a visit on the ledger by its due day, one still to
come by its placed day plus `due_in_days`. A visit the calendar does not show yet is never named: the notes never
know more than the calendar does (design ruling on #93). A way whose page has no finishing piece yet has no reach (None): it is unknown, never guessed.
The API, the page and the simulator all read this one function."""

from dataclasses import dataclass

from ..content import Entry, When
from ..passing.reach import placed_at, possible, to_come
from ..passing.beat_state import holds, standing
from ..supply.schedule import WEEK_DAYS
from ..state import State
from ..world import World


@dataclass(frozen=True)
class Reach:
    finished: bool
    open: bool
    """It can still be finished (True once finished)."""
    risk: str | None = None
    """The visit on the calendar whose settling unserved would close it, earliest deadline first; None when no single
    one would, or none the calendar shows yet."""
    by: int | None = None
    """The last day `risk` can still be served."""


def way_patrons(world: World) -> tuple[str, ...]:
    """Every patron with a way's page, in the order their first entry is listed."""
    return tuple(dict.fromkeys(e.about[1] for e in world.content.grimoire.entries if e.about[0] == "way"))


def pieces(world: World, patron: str) -> tuple[Entry, ...]:
    """The entries on `patron`'s way's page, in data order."""
    return tuple(e for e in world.content.grimoire.entries if e.about == ("way", patron))


def progress(state: State, world: World, patron: str) -> tuple[int, int]:
    """(pieces written, pieces to write in all) on `patron`'s page; Ebba's own count in neither."""
    written = {x for x, _ in state.learned}
    todo = [e for e in pieces(world, patron) if e.learned is not None]
    return sum(1 for e in todo if e.id in written), len(todo)


def _finish(world: World, patron: str) -> Entry | None:
    return next((e for e in pieces(world, patron) if e.finishes), None)


def can_finish(state: State, world: World, patron: str) -> bool | None:
    """The way is finished or can still be; None when its page has no finishing piece."""
    end = _finish(world, patron)
    if end is None or not isinstance(end.learned, When):
        return None
    return any(x == end.id for x, _ in state.learned) or possible(state, world, end.learned)


def on_calendar(state: State, world: World, visit: str) -> bool:
    """`visit` is on the calendar now: pinned on the ledger, or still to come on a day the calendar shows (today and
    the `WEEK_DAYS` from it) while its `when` holds, as the calendar expects visitors."""
    if any(o.visit == visit for o in state.ledger):
        return True
    at = to_come(state, world, visit)
    v = next((x for x in world.content.visits if x.id == visit), None)
    return v is not None and at is not None and at[0] < state.day + WEEK_DAYS and holds(state, world, v.when)


def _pending(state: State, world: World) -> list[tuple[int, str]]:
    """(deadline, visit) for every visit on the calendar still to settle, earliest first."""
    out = [(o.due, o.visit) for o in state.ledger]
    for v in world.content.visits:
        if standing(state, v.id) == "unmet" and on_calendar(state, world, v.id):
            day = (placed_at(world, v.id) or (state.day, 0))[0]
            out.append((day + (v.due_in_days or 0), v.id))
    return sorted(out)


def reach(state: State, world: World, patron: str) -> Reach | None:
    """Whether `patron`'s way is finished, can still be, and its last chance; None with no finishing piece."""
    end = _finish(world, patron)
    if end is None or not isinstance(end.learned, When):
        return None
    if any(x == end.id for x, _ in state.learned):
        return Reach(finished=True, open=True)
    if not possible(state, world, end.learned):
        return Reach(finished=False, open=False)
    for by, visit in _pending(state, world):
        if not possible(state, world, end.learned, gone=frozenset({visit})):
            return Reach(finished=False, open=True, risk=visit, by=by)
    return Reach(finished=False, open=True)
