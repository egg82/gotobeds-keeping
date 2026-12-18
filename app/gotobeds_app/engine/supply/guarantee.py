"""The ingredient guarantee with one sourcing a day (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): a
remedy's inputs are not only offered in a window (`short_between`, `schedule.py`) but can all be sourced in it by a player
who sources once a day from a lot on the cart that day, and tends the herb bed once a week, on any day, a lot's included
(`bed.py`). An input no sourcing brings (a trade visit's goods) needs none.

`unsourced(world, inputs, first, last)`: for a list of (ingredient, count) inputs, the ones that need a sourcing when no
single sourcing a day from `first` through `last`, with each week the window touches bringing the herb bed's `brings`
once, brings them all (one that no day offers included); empty when they can all be had. This is the floor read from the
moment a promise is accepted (#1149): the week of `first` counts the bed's `brings` whether it is tended yet or not, since
a week's plants are either in the bed or in hand from the tending; spending them on a cart lot after is the player's
choice. Inputs asking more than a capped herb bed lets the shop hold (`cap.past_cap`) are never had: those are returned
alone. A lot counts on a day only when its price is payable that day: one of its `wants` is a herb or a counter remedy a
player on no patron's route can hold by then (`payable`).
`unsourced_between(world, remedy, first, last)`: the same for the inputs of the first recipe (content order) that makes
`remedy`, empty when `short_between` already finds one offered on no day (that is its own reason)."""

from collections.abc import Iterable

from ..content import Sourcing
from ..make import stopped
from ..world import World
from .bed import week_of
from .cap import past_cap
from .lots import lots_on
from .schedule import offered, recipe_for, short_between


Key = int | tuple[str, int]
"""A day, or a herb bed's (sourcing, week): one sourcing a day, and a bed's week shares no day."""
Slot = tuple[Key, str, str, int]
"""A key, a sourcing, an ingredient it brings and which of the units it brings: one unit of an input takes one."""


def _plan(options: list[list[Slot]], chosen: dict[Key, str], taken: frozenset[Slot]) -> bool:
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
    sources = {d: [s for s in lots_on(world, d) if payable(world, s, d, last, memo)] for d in days}
    weeks = sorted({week_of(world, d) for d in days})
    needed = [(x, n) for x, n in inputs if x in sourced]
    units: list[list[Slot]] = [
        [*((d, s.id, x, k) for d in days for s in sources[d] for g, n in s.brings if g == x for k in range(n)),
         *(((s.id, w), s.id, x, k) for s in bed for w in weeks for g, n in s.brings if g == x for k in range(n))]
        for x, count in needed for _ in range(count)]
    return () if _plan(units, {}, frozenset()) else tuple(x for x, _ in needed)


def unsourced_between(world: World, remedy: str, first: int, last: int) -> tuple[str, ...]:
    recipe = recipe_for(world, remedy)
    if recipe is None or short_between(world, remedy, first, last):
        return ()
    return unsourced(world, recipe.inputs, first, last)
