"""Where a beat stands, for a scene's or visit's `when` (`content.When`): keyed on the ledger and the recorded results,
never on text; for a `when` on `trust`, on the patron's trust band; for one on `asked`, on whether that villager has
asked for a keeping (`standing/patrons.py`); for one on `hold`, on a band of the marsh's hold (`marsh/hold.py`); for one on `terms`, on the kind of the last
terms that patron was paid on (`counter/terms.py`); for one on `ending`, on the ending reached and its colouring, and for one on `door`, on the patron at that ending's door
(`endings/pick.py`), for one on `fiction`, on the colouring of the ending reached when it carries that fiction, and
for one on `way`, on how far that patron's way has come (`standing/pages.py`), and for one on `ring`, on where that ring
stands (`back_room/wall.py`). A
`when` of several conditions holds while every one does."""

from ..back_room.wall import ring_state
from ..content import When
from ..counter.terms import last_kind
from ..endings.pick import door_state, ending_state, fiction_state
from ..marsh.hold import hold_band
from ..standing.pages import way_state
from ..standing.patrons import asking, band
from ..state import State
from ..world import World


def standing(state: State, beat: str) -> str:
    """`"owed"` or `"open"` while `beat` is on the ledger (owed work, or undiagnosed); else the last result it recorded;
    else `"unmet"`."""
    entry = next((o for o in state.ledger if o.visit == beat), None)
    if entry is not None:
        return "owed" if entry.promised else "open"
    return next((r for b, r in reversed(state.results) if b == beat), "unmet")


def holds(state: State, world: World, when: When | None) -> bool:
    """`when` holds now; None always does."""
    if when is None:
        return True
    return all(_at(state, world, c) in c.states for c in when.conditions)


def _at(state: State, world: World, c: When) -> str:
    if c.ending is not None:
        return ending_state(state, world, c.ending)
    if c.door is not None:
        return door_state(state, world, c.door)
    if c.fiction is not None:
        return fiction_state(state, world, c.fiction)
    if c.way is not None:
        return way_state(state, world, c.way)
    if c.ring is not None:
        return ring_state(state, c.ring)
    if c.hold is not None:
        return hold_band(state, world, c.hold)
    if c.trust is not None:
        return band(state, c.trust)
    if c.terms is not None:
        return last_kind(state, world, c.terms)
    return asking(state, c.asked) if c.asked is not None else standing(state, c.beat or "")


def when_of(world: World, beat: str) -> When | None:
    """The `when` of the visit or scene `beat`, or None."""
    entry = next((v for v in world.content.visits if v.id == beat), None) or next(
        (s for s in world.content.scenes if s.id == beat), None)
    return None if entry is None else entry.when


def comes(state: State, world: World, beat: str) -> bool:
    """`beat` comes to the counter now: it has no `when`, or its `when` holds."""
    return holds(state, world, when_of(world, beat))
