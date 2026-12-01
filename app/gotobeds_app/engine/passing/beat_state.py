"""Where a beat stands, for a scene's or visit's `when` (`content.When`): keyed on the ledger and the recorded results,
never on text; or, for a `when` on `trust`, on the patron's trust band (`standing/patrons.py`); or, for a `when` on
`hold`, on a band of the marsh's hold (`marsh/hold.py`)."""

from ..content import When
from ..marsh.hold import hold_band
from ..standing.patrons import band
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
    if when.hold is not None:
        at = hold_band(state, world.calendar, when.hold)
    else:
        at = band(state, when.trust) if when.trust is not None else standing(state, when.beat or "")
    return at in when.states


def when_of(world: World, beat: str) -> When | None:
    """The `when` of the visit or scene `beat`, or None."""
    entry = next((v for v in world.content.visits if v.id == beat), None) or next(
        (s for s in world.content.scenes if s.id == beat), None)
    return None if entry is None else entry.when


def comes(state: State, world: World, beat: str) -> bool:
    """`beat` comes to the counter now: it has no `when`, or its `when` holds."""
    return holds(state, world, when_of(world, beat))
