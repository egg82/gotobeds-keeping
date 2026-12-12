"""The pool's visits owing a made remedy of a route's plant whose finish is not guaranteed on a day: the draw
(`counter/customers.py`, `off_on`) does not bring them that day."""

from dataclasses import dataclass, field

from ...passing.kept import Kept
from ...world import World


@dataclass
class _Guaranteed:
    """The route-plant remedies of a pool and, for each, the days its finish is guaranteed (worked out once, on asking), for the
    parts of the content that decide it."""
    parts: tuple[object, ...]
    routed: frozenset[str]
    days: dict[tuple[str, int], bool] = field(default_factory=dict[tuple[str, int], bool])


_guaranteed = Kept[None, _Guaranteed]()


def unfinished_on(world: World, day: int) -> frozenset[str]:
    """The pool's visits that owe a made remedy of a route's plant (`routed`) whose finish is not guaranteed by the pool's
    `promise_days` after `day` (`finishable`): the draw does not bring them that day. Kept for every world that shares the
    recipes, ingredients, sourcing, lots, picking and calendar, since a draw asks every played day."""
    pool, content = world.content.customers, world.content
    if pool is None or pool.promise_days is None:
        return frozenset()
    from ...supply.guarantee import finishable, routed  # the guarantee reads making, which reads the counter, which reads this module
    parts = (content.recipes, content.ingredients, content.lots, content.picking, pool.promise_days)
    kept = _guaranteed.of(content.sourcing, world.calendar)
    got = kept.get(None)
    if got is None or any(a is not b for a, b in zip(got.parts, parts)):
        owed = {r.hands_over for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None
                for r in v.on_outcome.values() if r.hands_over is not None}
        got = kept[None] = _Guaranteed(parts, frozenset(r for r in owed if routed(world, r)))

    def assured(remedy: str) -> bool:
        if (remedy, day) not in got.days:
            got.days[remedy, day] = finishable(world, remedy, day, day + (pool.promise_days or 0))
        return got.days[remedy, day]

    return frozenset(c.visit for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None
                     and not all(assured(r.hands_over) for r in v.on_outcome.values() if r.hands_over in got.routed))
