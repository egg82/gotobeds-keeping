"""The squeeze (docs/decisions/counter.md, "A promised remedy is set aside, and collected"): a promise and other open
promises needing the same input, with fewer units of it held and coming than they need between them. The guarantee is
per promise (`guarantee.py`), so it never refuses one; this only says when they lean on the same units.

`squeeze(state, world, remedy, due, visit)`: for a promise of `remedy` falling due on `due` (`visit` its own commission,
left out of the rivals), the first input of `remedy`'s recipe, in its order, that the open promises owing a remedy with
nothing set aside and none on the shelf, or owing a forgetting whose bundle binds it (`Forgetting.binds`, spent at the
burn), also need (`needs.py`, `promised`), when the shop holds and the supply calendar brings fewer of it than
they all need from today (tomorrow at night) through the latest of their due days, but at least one. None otherwise.
The units coming are the herb bed's and the cart's lots', day by day (`lots_on`); a lot bought today is already held,
and the bed comes once in each week not yet tended, with what it has grown (`bed.py`).
Each day's bring is clipped as `Source` would clip it (`cap.py`) against what is held plus what came before it, with
nothing used up on the way."""

from collections import Counter
from dataclasses import dataclass

from ..day import Slot
from ..state import State
from ..world import World
from .bed import grown, tended
from .cap import clip
from .lots import lots_on
from .needs import promised
from .schedule import recipe_for


@dataclass(frozen=True)
class Squeeze:
    ingredient: str
    rivals: tuple[str, ...]
    """The other promises' visit ids, in ledger order."""
    units: int
    """What the shop holds of `ingredient` and the supply calendar brings by `last`: fewer than the promises need."""
    last: int
    """The latest due day among the promise and its rivals."""


def _coming(state: State, world: World, ingredient: str, first: int, last: int) -> int:
    bought = {s for s, d in state.bought if d == state.day}
    bed = [s for s in world.content.sourcing if s.supply.kind == "herb_bed"]
    tendings = list(state.bought)
    came: Counter[str] = Counter()
    for d in range(max(first, 1), last + 1):
        beds = [s for s in bed if not tended(world, s, tendings, d)]
        for s in (*beds, *(lot for lot in lots_on(world, d) if not (d == state.day and lot.id in bought))):
            came.update(dict(clip(s, lambda x: state.held(x) + came[x], grown(world, s, tendings, d))))
        tendings += [(s.id, d) for s in beds]
    return came[ingredient]


def squeeze(state: State, world: World, remedy: str, due: int, visit: str) -> Squeeze | None:
    recipe = recipe_for(world, remedy)
    if recipe is None:
        return None
    first = state.day + (state.slot is Slot.NIGHT)
    for x, n in recipe.inputs:
        rivals = [(o, k) for o, k in promised(state, world, x) if o.visit != visit]
        if not rivals:
            continue
        last = max(due, *(o.due for o, _ in rivals))
        units = state.held(x) + _coming(state, world, x, first, last)
        if 0 < units < n + sum(k for _, k in rivals):
            return Squeeze(x, tuple(o.visit for o, _ in rivals), units, last)
    return None
