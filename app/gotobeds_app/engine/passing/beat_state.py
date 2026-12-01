"""Where a beat stands, for a scene's `when` (`content.When`): keyed on the ledger and the recorded results, never on
text."""

from ..state import State
from ..world import World


def standing(state: State, beat: str) -> str:
    """`"owed"` or `"open"` while `beat` is on the ledger (owed work, or undiagnosed); else the last result it recorded;
    else `"unmet"`."""
    entry = next((o for o in state.ledger if o.visit == beat), None)
    if entry is not None:
        return "owed" if entry.promised else "open"
    return next((r for b, r in reversed(state.results) if b == beat), "unmet")


def comes(state: State, world: World, beat: str) -> bool:
    """`beat` comes to the counter now: it is a visit, or a scene with no `when`, or one whose `when` holds."""
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    if scene is None or scene.when is None:
        return True
    return standing(state, scene.when.beat) in scene.when.states
