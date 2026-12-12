"""The hours of a counter remedy's cheapest finish, which `no_counter_time` asks the open counter slots to hold
(`slots.py`, `counter_time_left`)."""

from ..content import Recipe
from ..state import State
from .schedule import recipe_for
from ..world import World


def hours_now(state: State, recipe: Recipe) -> int:
    """The hours `Make(recipe)` costs at `state`: the entry for the times it has been made, the last once past them."""
    return recipe.hours[min(dict(state.made).get(recipe.id, 0), len(recipe.hours) - 1)]


def cheapest_finish(state: State, world: World, remedy: str) -> tuple[int, ...]:
    """The hours of each step that finishes `remedy` from `state`, in order, each done in one slot: the cheapest sourcing
    of each input the shop lacks, then the make. Empty for a remedy no recipe makes."""
    recipe = recipe_for(world, remedy)
    if recipe is None:
        return ()
    steps = [min(s.hours for s in world.content.sourcing if any(x == item for x, _ in s.brings))
             for item, n in recipe.inputs if state.held(item) < n
             and any(x == item for s in world.content.sourcing for x, _ in s.brings)]
    return (*steps, hours_now(state, recipe))
