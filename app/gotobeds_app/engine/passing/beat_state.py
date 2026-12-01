"""Where a beat stands, for a scene's or visit's `when` (`content.When`): keyed on the ledger and the recorded results,
never on text. A scene's `trust` (`content.TrustWhen`) keys on a patron's trust band the same way."""

from ..content import TrustWhen, When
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


def holds(state: State, when: When | None) -> bool:
    """`when` holds now; None always does."""
    return when is None or standing(state, when.beat) in when.states


def when_of(world: World, beat: str) -> When | None:
    """The `when` of the visit or scene `beat`, or None."""
    entry = next((v for v in world.content.visits if v.id == beat), None) or next(
        (s for s in world.content.scenes if s.id == beat), None)
    return None if entry is None else entry.when


def trusts(state: State, gate: TrustWhen | None) -> bool:
    """`gate` holds now; None always does."""
    return gate is None or band(state, gate.patron) in gate.bands


def comes(state: State, world: World, beat: str) -> bool:
    """`beat` comes to the counter now: its `when` holds, and a scene's `trust` too (each holds when absent)."""
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    return holds(state, when_of(world, beat)) and trusts(state, scene.trust if scene is not None else None)
