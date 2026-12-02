"""Whether everyone else is all right (story bible, Story tab, "Everyone else is all right"): no keeping, calling back or
forgetting was ever worked, and each patron's fate, the one the ending's scene shows, is met. A fate is read from the
results of the visits that can meet it (`Fate.met`, on the ending's row), so a later visit of the same patron makes up a
missed one, and no single visit is the whole of the ending. A visit still owed or open, or let go, lapsed or turned
down, did not meet it. `fate_state` is the one reading of a fate: the rule here and every `when` on `fate` use it."""

from ..content.model_endings import Fate
from ..content.model_when import When
from ..passing.stood import standing
from ..state import State
from ..world import World

NOT_REMEDIES = ("keeping", "calling_back", "forgetting")
"""Kinds of working that cause harm rather than undo it: any one of them rules the ending out."""

FATE_STATES = ("met", "unmet")
"""What a `when` on `fate` names: whether any one of that patron's visits in `Fate.met` stands met."""


def fates(world: World) -> tuple[Fate, ...]:
    """Every patron's fate, from Everyone else is all right's row; empty when the content has no such ending."""
    endings = world.content.endings
    row = None if endings is None else endings.of_kind("everyone_else")
    return () if row is None else row.fates


def fate_routes(world: World, patron: str) -> tuple[When, ...]:
    """The conditions any one of which meets `patron`'s fate; empty for a patron with no fate."""
    fate = next((f for f in fates(world) if f.patron == patron), None)
    return () if fate is None else fate.met


def fate_state(state: State, world: World, patron: str) -> str:
    """`"met"` while any visit that can meet `patron`'s fate stands in one of its states, else `"unmet"` (as for a
    patron with no fate)."""
    met = any(standing(state, w.beat or "") in w.states for w in fate_routes(world, patron))
    return "met" if met else "unmet"


def fixed_everything(state: State, world: World) -> bool:
    """No harmful working was done, and every patron's fate stands met."""
    if any(kind in NOT_REMEDIES for _, kind in state.workings):
        return False
    return all(fate_state(state, world, f.patron) == "met" for f in fates(world))
