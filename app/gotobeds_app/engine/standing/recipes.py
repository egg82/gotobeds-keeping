"""Which recipes the shopkeeper knows (docs/decisions/counter.md, "A recipe is known from a day or from a beat"): a recipe
is known from its `known_day`'s `known_slot` onward (later slots that day, and every later day), from the moment a scene
whose `guides_make` names it is at the counter and after it is seen, and, for a recipe whose remedy a pool visit can owe
(`pool_owes`), from the first accepted promise that owes its remedy (`State.diagnosed`)."""

from ..content import Recipe
from ..counter.order import counter
from ..day import ORDER
from ..state import State
from ..world import World


def pool_owes(world: World, recipe: Recipe) -> bool:
    """A reply of a visit in the customer pool hands over the remedy `recipe` makes."""
    pool = world.content.customers
    return pool is not None and any(r.hands_over == recipe.makes for v in pool.visits
                                    for r in world.content.visit_by_id[v].on_outcome.values())


def _owed(state: State, world: World, recipe: Recipe) -> bool:
    """A diagnosis served owed the remedy `recipe` makes: its outcome's reply hands it over. A refused promise never
    reaches `State.diagnosed`."""
    for v, _, remedy in state.diagnosed:
        visit = world.content.visit_by_id[v]
        reply = visit.on_outcome.get(world.cases[visit.case or ""].outcomes().get(remedy, ""))
        if reply is not None and reply.hands_over == recipe.makes:
            return True
    return False


def recipe_known(state: State, world: World, recipe: Recipe) -> bool:
    if (state.day, ORDER.index(state.slot)) >= (recipe.known_day, ORDER.index(recipe.known_slot)):
        return True
    if pool_owes(world, recipe) and _owed(state, world, recipe):
        return True
    guides = {s.id for s in world.content.scenes if s.guides_make == recipe.id}
    return counter(state, world) in guides or any(b in guides and r == "seen" for b, r in state.results)
