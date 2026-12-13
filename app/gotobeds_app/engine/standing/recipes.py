"""Which recipes the shopkeeper knows (docs/decisions/counter.md, "A recipe is known from a day or from a beat"): a recipe
is known from its `known_day`'s `known_slot` onward (later slots that day, and every later day), or from the moment a
scene whose `guides_make` names it is at the counter, and after it is seen."""

from ..content import Recipe
from ..counter.order import counter
from ..day import ORDER
from ..state import State
from ..world import World


def recipe_known(state: State, world: World, recipe: Recipe) -> bool:
    if (state.day, ORDER.index(state.slot)) >= (recipe.known_day, ORDER.index(recipe.known_slot)):
        return True
    guides = {s.id for s in world.content.scenes if s.guides_make == recipe.id}
    return counter(state, world) in guides or any(b in guides and r == "seen" for b, r in state.results)
