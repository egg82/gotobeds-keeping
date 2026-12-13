"""Which recipes the shopkeeper knows (docs/decisions/counter.md, "A recipe is known from a day or from a beat"): a recipe
is known from its `known_day`'s `known_slot` onward (later slots that day, and every later day), from the moment a scene
whose `guides_make` names it is at the counter and after it is seen, and, for a recipe whose remedy a pool visit can owe
(`pool_owes`), from the first accepted promise that owes its remedy (`State.diagnosed`)."""

from ..content import Content, Recipe
from ..counter.order import counter
from ..day import ORDER
from ..passing.kept import Kept
from ..state import State
from ..world import World


def pool_owes(world: World, recipe: Recipe) -> bool:
    """A reply of a visit in the customer pool hands over the remedy `recipe` makes."""
    return recipe.makes in _pool_handed(world.content)


_handed_kept = Kept[None, frozenset[str]]()


def _pool_handed(content: Content) -> frozenset[str]:
    """Every remedy a reply of a visit in the customer pool hands over, worked out once per content (`passing/kept.py`)."""
    kept = _handed_kept.of(content)
    found = kept.get(None)
    if found is None:
        pool = content.customers
        found = frozenset[str]() if pool is None else frozenset(
            r.hands_over for v in pool.visits for r in content.visit_by_id[v].on_outcome.values() if r.hands_over is not None)
        kept[None] = found
    return found


_guides_kept = Kept[str, frozenset[str]]()


def _guides(content: Content, recipe: str) -> frozenset[str]:
    """The scenes whose `guides_make` names `recipe`, worked out once per content and recipe."""
    kept = _guides_kept.of(content)
    found = kept.get(recipe)
    if found is None:
        found = frozenset(s.id for s in content.scenes if s.guides_make == recipe)
        kept[recipe] = found
    return found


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
    guides = _guides(world.content, recipe.id)
    return counter(state, world) in guides or any(b in guides and r == "seen" for b, r in state.results)
