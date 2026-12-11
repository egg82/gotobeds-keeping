"""The ingredient guarantee with one sourcing a day (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): a
remedy's inputs are not only offered in a window (`short_between`, `schedule.py`) but can all be sourced in it by a player
who sources once a day, from the herb bed or a lot on the cart that day. An input no sourcing brings (a trade visit's goods) needs none.

`unsourced(world, inputs, first, last)`: for a list of (ingredient, count) inputs, the ones that need a sourcing when no
single sourcing a day from `first` through `last` brings them all (one that no day offers included); empty when they can
all be had.
`unsourced_between(world, remedy, first, last)`: the same for the inputs of the first recipe (content order) that makes
`remedy`, empty when `short_between` already finds one offered on no day (that is its own reason)."""

from collections.abc import Iterable

from ..world import World
from .lots import lots_on
from .schedule import recipe_for, short_between


Slot = tuple[int, str, str, int]
"""A day, a sourcing, an ingredient it brings and which of the units it brings: one unit of an input takes one."""


def _plan(options: list[list[Slot]], chosen: dict[int, str], taken: frozenset[Slot]) -> bool:
    if not options:
        return True
    return any(slot not in taken and chosen.get(slot[0], slot[1]) == slot[1]
               and _plan(options[1:], {**chosen, slot[0]: slot[1]}, taken | {slot}) for slot in options[0])


def unsourced(world: World, inputs: Iterable[tuple[str, int]], first: int, last: int) -> tuple[str, ...]:
    days = range(max(first, 1), last + 1)
    sourced = {g for s in world.content.sourcing for g, _ in s.brings}
    bed = [s for s in world.content.sourcing if s.supply.kind == "herb_bed"]
    sources = {d: [*bed, *lots_on(world, d)] for d in days}
    needed = [(x, n) for x, n in inputs if x in sourced]
    units = [[(d, s.id, x, k) for d in days for s in sources[d] for g, n in s.brings if g == x for k in range(n)]
             for x, count in needed for _ in range(count)]
    return () if _plan(units, {}, frozenset()) else tuple(x for x, _ in needed)


def unsourced_between(world: World, remedy: str, first: int, last: int) -> tuple[str, ...]:
    recipe = recipe_for(world, remedy)
    if recipe is None or short_between(world, remedy, first, last):
        return ()
    return unsourced(world, recipe.inputs, first, last)
