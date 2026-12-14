"""What the shop needs stock for: the remedies something open is owed (`owed_remedies`), and whether goods coming would
unblock a recipe something needs (`unblocks`). The wait for an arrival (`blocked.py`) and the empty slot
(`passing/empty.py`) both read them. `owed_inputs` is the stock each piece of owed work needs, which the herb bed keeps an
afternoon for (`source.py`, `feeds_owed`); `promised`, `waiting_on` and `held_for` are what the open promises need of one thing, which
the squeeze (`squeeze.py`) and a payment named by no one (`source.py`, `price`) read."""

from ..content import Recipe
from ..make import makeable
from ..state import Open, State
from ..stock import counted
from ..world import World
from .schedule import CERTAIN_DAYS, placed_on, recipe_for


def owed_remedies(state: State, world: World) -> frozenset[str]:
    """The remedies something open is owed: those more commissions on the ledger owe, with none set aside for them, than
    the shop holds, and those a trade the calendar shows coming for certain (placed today or in the `CERTAIN_DAYS` after, its `when` holding, not yet
    gone) takes while the shop holds nothing it takes. A trade that `settles` makes itself at the counter, so it is
    owed nothing made ahead."""
    waiting = [o.owes for o in state.ledger if o.owes is not None and not o.set_aside]
    owed = {r for r in waiting if waiting.count(r) > state.held(r)}
    gone = {b for b, _ in state.results} | set(state.passed)
    traded = {r for d in range(state.day, state.day + CERTAIN_DAYS + 1) for v in placed_on(state, world, d)
              if v.kind == "trade" and not v.settles and v.id not in gone and not any(state.held(x) for x in v.wants) for r in v.wants}
    return frozenset(owed | traded)


def unblocks(state: State, world: World, needed: list[Recipe], brings: frozenset[str], day: int) -> bool:
    """Some recipe of `needed` cannot be made now, is known by `day`, and every input the shop holds too few of is in
    `brings`."""
    ready = {r.id for r in makeable(state, world)}
    for recipe in needed:
        short = {x for x, n in recipe.inputs if state.held(x) < n}
        if recipe.id not in ready and recipe.known_day <= day and short and short <= brings:
            return True
    return False


def owed_inputs(state: State, world: World) -> tuple[tuple[tuple[str, int], ...], ...]:
    """The stock each piece of owed work needs, as (ingredient, count) inputs: the inputs of each recipe known by today
    whose remedy is owed (`owed_remedies`), then the plants each owed forgetting's bundle binds (`Forgetting.binds`, none
    when its asker brings the herbs), in ledger order."""
    owed = owed_remedies(state, world)
    recipes = tuple(r.inputs for r in world.content.recipes if r.makes in owed and r.known_day <= state.day)
    return (*recipes, *(counted(world.forgettings[o.forgets].binds) for o in state.ledger if o.forgets is not None))


def _needs(world: World, owed: Open, ingredient: str) -> int:
    if owed.forgets is not None:
        return world.forgettings[owed.forgets].binds.count(ingredient)
    recipe = recipe_for(world, owed.owes or "")
    return 0 if recipe is None else sum(n for x, n in recipe.inputs if x == ingredient)


def promised(state: State, world: World, ingredient: str) -> tuple[tuple[Open, int], ...]:
    """The open promises whose work uses `ingredient`, each with how many, in ledger order: an owed forgetting whose bundle
    binds it, and a promised remedy with nothing set aside and none on the shelf whose recipe takes it."""
    open_ = (o for o in state.ledger if o.forgets is not None or (
        o.owes is not None and not o.set_aside and state.held(o.owes) == 0))
    return tuple((o, k) for o in open_ if (k := _needs(world, o, ingredient)) > 0)


def waiting_on(state: State, ingredient: str) -> tuple[Open, ...]:
    """The open promises owed `ingredient` itself as a made remedy, with none set aside for them, in ledger order."""
    return tuple(o for o in state.ledger if o.owes == ingredient and not o.set_aside)


def held_for(state: State, world: World, ingredient: str) -> tuple[Open, ...]:
    """The open promises `ingredient` is held for: those that need it (`promised`) and those waiting on it as a made
    remedy (`waiting_on`), while the shop holds some and no more of it than they need between them. Empty otherwise."""
    needing = promised(state, world, ingredient)
    waiting = waiting_on(state, ingredient)
    held = state.held(ingredient)
    return (*(o for o, _ in needing), *waiting) if 0 < held <= sum(k for _, k in needing) + len(waiting) else ()
