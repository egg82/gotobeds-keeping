"""What the shopkeeper knows (docs/systems.md, "Grimoire"): the grimoire entries a save has written, and which
ingredients' tags it knows.

An entry with no `learned` is on its page from the start. Any other is written, onto `State.learned` with the day, after
the first command (or the new game) that leaves its `learned` holding: a `when` on a beat, a trust band or the hold, read as a
scene's is (`passing/beat_state.py`); `Used(ingredient)`, true once making something has used that ingredient up
(`State.used`); or `Made(recipe)`, true once a `Make` of that recipe has been committed, stopped by a kept input or not
(`State.tried`). `make.py` records both. A written entry is never removed, whatever happens after.

An ingredient's tags are known from the start when it grows in the herb bed (the story bible: the shopkeeper starts
knowing only the herb bed), and otherwise once it has been used."""

from dataclasses import replace

from ..content import Ingredient, Made, Used, When
from ..passing.beat_state import holds
from ..state import State
from ..world import World


def _holds(state: State, world: World, learned: When | Used | Made) -> bool:
    if isinstance(learned, Used):
        return any(x == learned.ingredient for x, _ in state.used)
    if isinstance(learned, Made):
        return any(x == learned.recipe for x, _ in state.tried)
    return holds(state, world, learned)


def write(state: State, world: World) -> State:
    """`state` with every entry whose `learned` holds and that is not yet written appended to `learned`, dated today, in
    data order."""
    done = {x for x, _ in state.learned}
    new = tuple((e.id, state.day) for e in world.content.grimoire.entries
                if e.learned is not None and e.id not in done and _holds(state, world, e.learned))
    return replace(state, learned=state.learned + new) if new else state


def use(state: State, ingredients: tuple[str, ...]) -> State:
    """`state` with each of `ingredients` not used before recorded on `used`, dated today."""
    seen = {x for x, _ in state.used}
    new = tuple((x, state.day) for x in dict.fromkeys(ingredients) if x not in seen)
    return replace(state, used=state.used + new) if new else state


def tried(state: State, recipe: str) -> State:
    """`state` with `recipe` recorded on `tried`, dated today, unless it is there already."""
    return state if any(x == recipe for x, _ in state.tried) else replace(state, tried=(*state.tried, (recipe, state.day)))


def tags_known(state: State, ingredient: Ingredient) -> bool:
    """The shopkeeper knows `ingredient`'s tags: it grows in the herb bed, or making something has used it up."""
    return any(s.kind == "herb_bed" for s in ingredient.supplies) or any(x == ingredient.id for x, _ in state.used)
