"""The ingredient guarantee with one sourcing a day (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): a
remedy's inputs are not only offered in a window (`short_between`, `schedule.py`) but can all be sourced in it by a player
who sources once a day, from the herb bed or a lot on the cart that day. An input no sourcing brings (a trade visit's goods) needs none.

`unsourced(world, inputs, first, last)`: for a list of (ingredient, count) inputs, the ones that need a sourcing when no
single sourcing a day from `first` through `last` brings them all (one that no day offers included); empty when they can
all be had. Inputs asking more than a capped herb bed lets the shop hold (`cap.past_cap`) are never had: those are
returned alone. A lot counts on a day only when its price is payable that day: one of its `wants` is a herb or a counter
remedy a player on no patron's route can hold by then (`payable`).
`unkept(state, world, inputs, due)`: the floor at acceptance (#1149): no herb promise is unkeepable from the moment it is
accepted. The inputs the shop holds fewer of than `inputs` asks, short by that many, that `unsourced` finds no way to
source from the first afternoon still ahead through `due`; empty when what is held and what can be sourced cover them.
What is held counts whatever else it is held for: the guarantee is per promise, and a squeeze is shown, never refused.
`unsourced_between(world, remedy, first, last)`: the same for the inputs of the first recipe (content order) that makes
`remedy`, empty when `short_between` already finds one offered on no day (that is its own reason)."""

from collections.abc import Iterable

from ..content import Sourcing
from ..day import ORDER
from ..make import stopped
from ..state import State
from ..world import World
from .cap import past_cap
from .comes import SOURCING_SLOT
from .lots import lots_on
from .schedule import offered, recipe_for, short_between


Slot = tuple[int, str, str, int]
"""A day, a sourcing, an ingredient it brings and which of the units it brings: one unit of an input takes one."""


def _plan(options: list[list[Slot]], chosen: dict[int, str], taken: frozenset[Slot]) -> bool:
    if not options:
        return True
    return any(slot not in taken and chosen.get(slot[0], slot[1]) == slot[1]
               and _plan(options[1:], {**chosen, slot[0]: slot[1]}, taken | {slot}) for slot in options[0])


def _since(world: World, item: str, horizon: int, memo: dict[str, int | None]) -> int | None:
    """The first day up to `horizon` by which a player on no patron's route can hold `item`: a herb offered on it (the herb
    bed, a calendar event or an ungated trade), or a counter remedy a recipe makes from such herbs once known."""
    if item not in memo:
        memo[item] = None
        herb = next((d for d in range(1, horizon + 1) if offered(world, item, d)), None) if item in {i.id for i in world.content.ingredients} else None
        made = [max(r.known_day, *(d or horizon + 1 for d in (_since(world, x, horizon, memo) for x, _ in r.inputs)))
                for r in world.content.recipes if r.makes == item and not stopped(world, r)]
        found = [d for d in (herb, *made) if d is not None and d <= horizon]
        memo[item] = min(found) if found else None
    return memo[item]


def payable(world: World, lot: Sourcing, day: int, horizon: int, memo: dict[str, int | None]) -> bool:
    """`lot` asks nothing, or one of its `wants` can be held by `day` (`_since`)."""
    bed = {i.id for i in world.content.ingredients if any(x.kind == "herb_bed" for x in i.supplies)}
    return not lot.wants or any(w in bed for w in lot.wants) or any(
        (d := _since(world, w, horizon, memo)) is not None and d <= day for w in lot.wants)


def unsourced(world: World, inputs: Iterable[tuple[str, int]], first: int, last: int) -> tuple[str, ...]:
    inputs = tuple(inputs)
    if over := past_cap(world.content, inputs):
        return tuple(x for x, _, _ in over)
    days = range(max(first, 1), last + 1)
    memo: dict[str, int | None] = {}
    sourced = {g for s in world.content.sourcing for g, _ in s.brings}
    bed = [s for s in world.content.sourcing if s.supply.kind == "herb_bed"]
    sources = {d: [*bed, *(s for s in lots_on(world, d) if payable(world, s, d, last, memo))] for d in days}
    needed = [(x, n) for x, n in inputs if x in sourced]
    units = [[(d, s.id, x, k) for d in days for s in sources[d] for g, n in s.brings if g == x for k in range(n)]
             for x, count in needed for _ in range(count)]
    return () if _plan(units, {}, frozenset()) else tuple(x for x, _ in needed)


def unkept(state: State, world: World, inputs: Iterable[tuple[str, int]], due: int) -> tuple[str, ...]:
    short = tuple((x, n - state.held(x)) for x, n in inputs if n > state.held(x))
    if not short:
        return ()
    return unsourced(world, short, state.day + (ORDER.index(state.slot) > ORDER.index(SOURCING_SLOT)), due)


def unsourced_between(world: World, remedy: str, first: int, last: int) -> tuple[str, ...]:
    recipe = recipe_for(world, remedy)
    if recipe is None or short_between(world, remedy, first, last):
        return ()
    return unsourced(world, recipe.inputs, first, last)
