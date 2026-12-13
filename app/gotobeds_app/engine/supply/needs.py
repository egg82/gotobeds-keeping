"""What the shop needs stock for: the remedies something open is owed (`owed_remedies`), and whether goods coming would
unblock a recipe something needs (`unblocks`). The wait for an arrival (`blocked.py`) and the empty slot
(`passing/empty.py`) both read them."""

from ..content import Recipe
from ..make import makeable
from ..state import State
from ..world import World
from .schedule import CERTAIN_DAYS, placed_on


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
