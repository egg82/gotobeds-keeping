"""Whether everyone else is all right (story bible, Story tab, "Everyone else is all right"): no keeping, calling back or
forgetting was ever worked, and each patron's fate, the one the ending's scene shows, is met. A fate is read from the
results of the visits that can meet it (`Fate.met`, on the ending's row), so a later visit of the same patron makes up a
missed one, and no single visit is the whole of the ending. A visit still owed or open, or let go, lapsed or turned
down, did not meet it."""

from ..passing.stood import standing
from ..state import State
from ..world import World

NOT_REMEDIES = ("keeping", "calling_back", "forgetting")
"""Kinds of working that cause harm rather than undo it: any one of them rules the ending out."""


def fixed_everything(state: State, world: World) -> bool:
    """No harmful working was done, and every patron's fate stands met."""
    endings = world.content.endings
    row = None if endings is None else endings.of_kind("everyone_else")
    if any(kind in NOT_REMEDIES for _, kind in state.workings):
        return False
    fates = () if row is None else row.fates
    return all(any(standing(state, w.beat or "") in w.states for w in fate.met) for fate in fates)
