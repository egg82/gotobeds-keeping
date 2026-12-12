"""The load-time check that accepted work's ingredients are offered in time, and can be sourced in it a day at a time
(docs/decisions/days.md, "The game is deterministic; chance decides flavour only"; docs/decisions/trade.md, "The cart's lots
turn in a fixed order"; the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine.counter.customers import off_on, waiting_on
from ..engine import WEEK_DAYS, Calendar, Content, World, routed, short_between, unsourced, unsourced_between
from .problem import Problem


def _placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def _pool_promises(content: Content, calendar: Calendar, world: World) -> Iterator[Problem]:
    """`not_offered_in_time` and `not_sourced_in_time` at `customers.pool[i].visit` for a pool visit that can owe a made
    remedy on a played day it can come on, whose inputs are not offered, or cannot be sourced a day at a time, by the
    pool's `promise_days` after it. A remedy made from a route's plant is held to nothing here: the draw brings it only on the
    days its finish is guaranteed (`unfinished_on`)."""
    pool = content.customers
    if pool is None or pool.promise_days is None:
        return
    for day in (d for d in content.days.played if d.customers):
        facts = calendar.facts(day.day)
        off = waiting_on(world, day.day, None)
        for i, c in enumerate(pool.pool):
            if (c.seasons is not None and facts.season not in c.seasons) or c.visit in off:
                continue
            visit = content.visit_by_id.get(c.visit)
            for r in () if visit is None else visit.on_outcome.values():
                if r.hands_over is None or routed(world, r.hands_over):
                    continue
                end = day.day + pool.promise_days
                for reason, found in (("not_offered_in_time", short_between(world, r.hands_over, day.day, end)),
                                      ("not_sourced_in_time", unsourced_between(world, r.hands_over, day.day, end))):
                    if found:
                        yield Problem(f"customers.pool[{i}].visit", reason, (*found, f"day {day.day}"))


def owed_drawable(content: Content, calendar: Calendar, world: World) -> Iterator[Problem]:
    """`never_drawable` at `customers.pool[i].seasons[j]` for a pool visit that can owe a made remedy and that the draw
    brings on no played day of that season (`off_on`): a season it is listed for where it can never come."""
    pool = content.customers
    if pool is None:
        return
    days: dict[str, list[int]] = {}
    for d in (d for d in content.days.played if d.customers):
        season = calendar.facts(d.day).season
        if season is not None:
            days.setdefault(season, []).append(d.day)
    off = {d: off_on(world, d, None) for ds in days.values() for d in ds}
    for i, c in enumerate(pool.pool):
        visit = content.visit_by_id.get(c.visit)
        if visit is None or not any(r.hands_over is not None for r in visit.on_outcome.values()):
            continue
        for j, s in enumerate(c.seasons or ()):
            if all(c.visit in off[d] for d in days.get(s, ())):
                yield Problem(f"customers.pool[{i}].seasons[{j}]", "never_drawable", (s,))


def check_supply(content: Content, calendar: Calendar) -> Iterator[Problem]:
    world = World(calendar, content)
    yield from _pool_promises(content, calendar, world)
    yield from owed_drawable(content, calendar, world)
    placed = _placed_days(content)
    for i, v in enumerate(content.visits):
        day = placed.get(v.id)
        if day is None or v.due_in_days is None:
            continue
        for k, r in v.on_outcome.items():
            if r.hands_over is None:
                continue
            short = short_between(world, r.hands_over, day, day + v.due_in_days)
            if short:
                yield Problem(f"visits[{i}].on_outcome.{k}.hands_over", "not_offered_in_time", short)
            cart = unsourced_between(world, r.hands_over, day, day + v.due_in_days)
            if cart:
                yield Problem(f"visits[{i}].on_outcome.{k}.hands_over", "not_sourced_in_time", cart)
    for i, sc in enumerate(content.scenes):
        day, want = placed.get(sc.id), sc.wants
        if day is None or want is None:
            continue
        recipe = next((r for r in content.recipes if r.id == want.recipe), None)
        bad = () if recipe is None else unsourced(world, recipe.inputs, day, day + WEEK_DAYS - 1)
        if bad:
            yield Problem(f"scenes[{i}].wants", "not_sourced_in_time", bad)
