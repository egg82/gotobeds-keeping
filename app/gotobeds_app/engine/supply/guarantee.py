"""The ingredient guarantee with one sourcing a day (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): a
remedy's inputs are not only offered in a window (`short_between`, `schedule.py`) but can all be sourced in it by a player
who sources once a day, from the herb bed, a lot on the cart that day or one of Bryony's routes in season that day
(`comes.py`, `comes_in`, `brings_on`; a player whose walks have stopped chose that). An input no sourcing brings (a trade visit's goods) needs none.

`unsourced(world, inputs, first, last)`: for a list of (ingredient, count) inputs, the ones that need a sourcing when no
single sourcing a day from `first` through `last` brings them all (one that no day offers included); empty when they can
all be had. A lot counts on a day only when its price is payable that day: one of its `wants` is a herb or a counter
remedy a player on no patron's route can hold by then (`payable`).
`unsourced_between(world, remedy, first, last)`: the same for the inputs of the first recipe (content order) that makes
`remedy`, empty when `short_between` already finds one offered on no day (that is its own reason)."""

from collections.abc import Iterable

from ..content import Sourcing
from ..make import stopped
from ..world import World
from .comes import SOURCING_SLOT, brings_on, comes_in, is_route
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
    days = range(max(first, 1), last + 1)
    memo: dict[str, int | None] = {}
    sourced = {g for s in world.content.sourcing for g, _ in s.brings}
    bed = [s for s in world.content.sourcing if s.supply.kind == "herb_bed"]
    routes = [s for s in world.content.sourcing if is_route(world, s)]
    sources = {d: [*bed, *(s for s in lots_on(world, d) if payable(world, s, d, last, memo)),
                   *(s for s in routes if comes_in(world, s, d, SOURCING_SLOT))] for d in days}
    needed = [(x, n) for x, n in inputs if x in sourced]
    units = [[(d, s.id, x, k) for d in days for s in sources[d] for g, n in brings_on(world, s, d) if g == x for k in range(n)]
             for x, count in needed for _ in range(count)]
    return () if _plan(units, {}, frozenset()) else tuple(x for x, _ in needed)


def unsourced_between(world: World, remedy: str, first: int, last: int) -> tuple[str, ...]:
    recipe = recipe_for(world, remedy)
    if recipe is None or short_between(world, remedy, first, last):
        return ()
    return unsourced(world, recipe.inputs, first, last)


def finishable(world: World, remedy: str, first: int, last: int) -> bool:
    """`remedy` is offered, and can be sourced a day at a time, from `first` through `last`: the pool's promise is kept on `first`."""
    return not short_between(world, remedy, first, last) and not unsourced_between(world, remedy, first, last)


def routed(world: World, remedy: str) -> bool:
    """An input of the first recipe that makes `remedy` is one only Bryony's routes bring: the draw leaves its owing visits
    off the days its finish is not guaranteed (`counter/draw/unfinished.py`, `unfinished_on`)."""
    recipe = recipe_for(world, remedy)
    return recipe is not None and any(x in {g for s in world.content.sourcing if is_route(world, s) for g, _ in s.brings}
                                      for x, _ in recipe.inputs)
