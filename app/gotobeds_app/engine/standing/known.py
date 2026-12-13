"""What the shopkeeper knows (docs/systems/engine.md, "Grimoire"): the grimoire entries a save has written, and which
ingredients' tags it knows.

An entry with no `learned` is on its page from the start. Any other is written, onto `State.learned` with the day, after
the first command (or the new game) that leaves its `learned` holding: a `when` on a beat, a trust band or the hold, read as a
scene's is (`passing/beat_state.py`); `Used(ingredient)`, true once making something has used that ingredient up
(`State.used`); or `Made(recipe)`, true once a `Make` of that recipe has been committed, stopped by a kept input or not
(`State.tried`), `make.py` recording both; or `Paid(term)`, true once that secret term is paid (`counter/terms.py`); or `Found(shelf)`, true once the shelf's clue is seen (`counter/clue.py`); or `Met(villager)`, true once they are met, and
`Shown(beat)`, true once that beat has reached the counter (`met.py`); or `Concluded(visit)`, true once that diagnosis visit has a result (`State.results`), served or let go. A written entry is never removed, whatever happens after.

An ingredient's tags are known from the start when it grows in the herb bed (the story bible: the shopkeeper starts
knowing only the herb bed), and otherwise once it has been used or a patron's paid secret about it is written."""

from ..content import Concluded, Content, Found, Ingredient, Learned, Made, Met, Paid, Shown, Used, When
from ..counter.clue import seen
from ..counter.terms import paid
from ..passing.beat_state import holds
from ..passing.kept import Kept
from .met import met, shown
from ..state import State, replace
from ..world import World


Asked = Paid | Found | When
"""A `learned` read off the state itself, not off one of `write`'s logged sets."""

Row = tuple[str, str | None, str, Asked | None]
"""An entry with a `learned`: its id; for a `learned` that holds once a key is on one of `write`'s logged sets, that set
and the key, and None; for any other, None, "" and the `learned`."""


def _row(entry: str, learned: Learned) -> Row:
    if isinstance(learned, Concluded):
        return entry, "results", learned.visit, None
    if isinstance(learned, Used):
        return entry, "used", learned.ingredient, None
    if isinstance(learned, Made):
        return entry, "tried", learned.recipe, None
    if isinstance(learned, Met):
        return entry, "met", learned.villager, None
    if isinstance(learned, Shown):
        return entry, "shown", learned.beat, None
    return entry, None, "", learned


def _holds(state: State, world: World, learned: Asked | None) -> bool:
    if isinstance(learned, Paid):
        return paid(state, learned.term)
    if isinstance(learned, Found):
        return seen(state, learned.shelf)
    return holds(state, world, learned)


_rows_kept = Kept[None, tuple[Row, ...]]()


def _rows(content: Content) -> tuple[Row, ...]:
    """Every entry with a `learned`, in data order, read once per content (`passing/kept.py`)."""
    kept = _rows_kept.of(content)
    found = kept.get(None)
    if found is None:
        found = tuple(_row(e.id, e.learned) for e in content.grimoire.entries if e.learned is not None)
        kept[None] = found
    return found


def write(state: State, world: World) -> State:
    """`state` with every entry whose `learned` holds and that is not yet written appended to `learned`, dated today, in
    data order; repeated until none is new, so an entry keyed on another's writing (a name on Ebba's list read through
    the hold's `names`) is written the same day."""
    logged = {"results": {b for b, _ in state.results}, "used": {x for x, _ in state.used},
              "tried": {x for x, _ in state.tried}, "met": set(met(state)), "shown": set(shown(state))}
    rows = _rows(world.content)
    while True:
        done = {x for x, _ in state.learned}
        new = tuple((i, state.day) for i, kind, key, learned in rows if i not in done
                    and (key in logged[kind] if kind is not None else _holds(state, world, learned)))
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
