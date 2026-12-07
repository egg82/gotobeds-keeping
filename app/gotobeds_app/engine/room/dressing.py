"""The piece standing in each of the room's places now (docs/decisions/presentation.md, "The room changes with the
story"): a place's first option whose `when` holds (`passing/beat_state.py`), read off the state the view is shown
from, so two scenes on one night show what the slot the view is read at holds."""

from ..content.kinds.dressing import Dressing
from ..passing.beat_state import holds
from ..state import State
from ..world import World


def dressing(state: State, world: World) -> dict[str, str | None]:
    """Each place's piece by place id, in content order; None where it shows nothing. Empty without dressing content."""
    found: Dressing | None = world.content.dressing
    if found is None:
        return {}
    return {p.id: next((o.prop for o in p.options if holds(state, world, o.when)), None) for p in found.places}
