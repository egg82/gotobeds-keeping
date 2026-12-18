"""The herb bed's weekly yield (#1149): a `herb_bed` sourcing grows its `brings` once a calendar week (Monday through
Sunday), and a tending picks what has grown. A week not tended waits in the bed, each plant up to the sourcing's `cap`;
a tending empties the bed, so a second tending in the same week finds nothing and `Source` refuses it `already_bought`.
A tending is recorded on `State.bought` as a cart lot is, and a week's tending may share a day with a lot.

`week_of(world, day)`: the calendar week `day` falls in, 0 for day 1's.
`tended(world, sourcing, bought, day)`: `sourcing` is a herb bed `bought` records a tending of in `day`'s week.
`grown(world, sourcing, bought, day)`: what `sourcing` has to pick on `day`. For a herb bed, each `brings` count once for
each week begun since its last tending on `bought` (for every week through `day`'s when it was never tended), up to its
`cap`; nothing in a week it was tended. Any other sourcing: its `brings`."""

from collections.abc import Iterable

from ..content import Sourcing
from ..world import World


def week_of(world: World, day: int) -> int:
    return (day - 1 + world.calendar.date_of(1).weekday()) // 7


def _last(world: World, sourcing: Sourcing, bought: Iterable[tuple[str, int]]) -> int | None:
    last = max((d for s, d in bought if s == sourcing.id), default=None)
    return None if last is None else week_of(world, last)


def tended(world: World, sourcing: Sourcing, bought: Iterable[tuple[str, int]], day: int) -> bool:
    return sourcing.supply.kind == "herb_bed" and _last(world, sourcing, bought) == week_of(world, day)


def grown(world: World, sourcing: Sourcing, bought: Iterable[tuple[str, int]], day: int) -> tuple[tuple[str, int], ...]:
    if sourcing.supply.kind != "herb_bed":
        return sourcing.brings
    last = _last(world, sourcing, bought)
    weeks = week_of(world, day) - (-1 if last is None else last)
    cap = sourcing.cap
    return tuple((x, n * weeks if cap is None else min(cap, n * weeks)) for x, n in sourcing.brings)
