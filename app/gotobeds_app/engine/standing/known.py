"""What the shopkeeper knows (docs/systems.md, "Grimoire"): the grimoire entries a save has written, and which
ingredients' tags it knows.

An entry with no `learned` is on its page from the start. Any other is written, onto `State.learned` with the day, after
the first command (or the new game) that leaves its `learned` holding: a `when` on a beat, a trust band or the hold, read as a
scene's is (`passing/beat_state.py`); `Used(ingredient)`, true once making something has used that ingredient up
(`State.used`); or `Made(recipe)`, true once a `Make` of that recipe has been committed, stopped by a kept input or not
(`State.tried`), `make.py` recording both; or `Paid(term)`, true once that secret term is paid (`counter/terms.py`); or `Found(shelf)`, true once the shelf's clue is seen (`counter/clue.py`); or `Met(villager)`, true once they are met, and
`Shown(beat)`, true once that beat has reached the counter (`met.py`); or `Concluded(visit)`, true once that diagnosis visit has a result (`State.results`), served or let go. A written entry is never removed, whatever happens after.

An ingredient's tags are known from the start when it grows in the herb bed (the story bible: the shopkeeper starts
knowing only the herb bed), and otherwise once it has been used or a patron's paid secret about it is written."""

from dataclasses import replace
from functools import cached_property

from ..content import Concluded, Found, Ingredient, Learned, Made, Met, Paid, Shown, Used
from ..counter.clue import seen
from ..counter.terms import paid
from ..passing.beat_state import holds
from .met import met, shown
from ..state import State
from ..world import World


class _Logged:
    """What `state` has logged, each read the first time an entry asks for it: `learned` is the only field `write`
    changes, so the readings hold for every pass."""

    def __init__(self, state: State) -> None:
        self._state = state

    @cached_property
    def results(self) -> set[str]:
        return {b for b, _ in self._state.results}

    @cached_property
    def used(self) -> set[str]:
        return {x for x, _ in self._state.used}

    @cached_property
    def tried(self) -> set[str]:
        return {x for x, _ in self._state.tried}

    @cached_property
    def met(self) -> frozenset[str]:
        return met(self._state)

    @cached_property
    def shown(self) -> frozenset[str]:
        return shown(self._state)


def _holds(state: State, world: World, learned: Learned, logged: _Logged) -> bool:
    if isinstance(learned, Concluded):
        return learned.visit in logged.results
    if isinstance(learned, Used):
        return learned.ingredient in logged.used
    if isinstance(learned, Made):
        return learned.recipe in logged.tried
    if isinstance(learned, Paid):
        return paid(state, learned.term)
    if isinstance(learned, Found):
        return seen(state, learned.shelf)
    if isinstance(learned, Met):
        return learned.villager in logged.met
    if isinstance(learned, Shown):
        return learned.beat in logged.shown
    return holds(state, world, learned)


def write(state: State, world: World) -> State:
    """`state` with every entry whose `learned` holds and that is not yet written appended to `learned`, dated today, in
    data order; repeated until none is new, so an entry keyed on another's writing (a name on Ebba's list read through
    the hold's `names`) is written the same day."""
    logged = _Logged(state)
    while True:
        done = {x for x, _ in state.learned}
        new = tuple((e.id, state.day) for e in world.content.grimoire.entries
                    if e.learned is not None and e.id not in done and _holds(state, world, e.learned, logged))
        if not new:
            return state
        state = replace(state, learned=state.learned + new)


def use(state: State, ingredients: tuple[str, ...]) -> State:
    """`state` with each of `ingredients` not used before recorded on `used`, dated today."""
    seen = {x for x, _ in state.used}
    new = tuple((x, state.day) for x in dict.fromkeys(ingredients) if x not in seen)
    return replace(state, used=state.used + new) if new else state


def tried(state: State, recipe: str) -> State:
    """`state` with `recipe` recorded on `tried`, dated today, unless it is there already."""
    return state if any(x == recipe for x, _ in state.tried) else replace(state, tried=(*state.tried, (recipe, state.day)))


def tags_known(state: State, world: World, ingredient: Ingredient) -> bool:
    """The shopkeeper knows `ingredient`'s tags: it grows in the herb bed, making something has used it up, or a patron
    has told them, as a secret paid for night work: an entry about it `learned` by `Paid` is written."""
    if any(s.kind == "herb_bed" for s in ingredient.supplies) or any(x == ingredient.id for x, _ in state.used):
        return True
    written = {x for x, _ in state.learned}
    return any(e.id in written and isinstance(e.learned, Paid) and e.about == ("ingredient", ingredient.id)
               for e in world.content.grimoire.entries)
