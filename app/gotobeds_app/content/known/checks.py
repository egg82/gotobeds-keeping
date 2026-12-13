"""The load-time check that a remedy owed at the counter has a recipe known by then (docs/decisions/counter.md, "A recipe
is known from a day or from a beat"): every visit that can owe a made remedy, placed on a played day or drawn from the
pool on a played customer day, comes on or after the day and slot the first recipe making that remedy is known from.
The reasons and their `where` paths: `content/__init__.py`."""

from collections.abc import Iterator

from ...engine.counter.customers import off_on
from ...engine.day import ORDER
from ...engine import Calendar, Content, Recipe, Slot, Visit, World, recipe_for
from ...engine.standing.recipes import pool_owes
from ..problem import Problem


def _known_at(content: Content, recipe: Recipe) -> tuple[int, Slot]:
    """The earliest day and slot `recipe` is known in: its `known_from`, or the slot a scene that guides its make is
    placed in (`make.py`, `_known`)."""
    guides = {s.id for s in content.scenes if s.guides_make == recipe.id}
    placed = [(d.day, slot) for d in content.days.played for slot, beats in d.beats.items() if guides & set(beats)]
    return min([(recipe.known_day, recipe.known_slot), *placed], key=lambda x: (x[0], ORDER.index(x[1])))


def _early(world: World, visit: Visit, day: int, slot: Slot) -> Iterator[tuple[str, tuple[str, ...]]]:
    """(outcome key, detail) for each reply of `visit` that owes a remedy whose recipe is not known yet at `day`'s `slot`:
    the recipe, the day and slot it is known from, and the day and slot the visit comes. A recipe whose remedy a pool visit
    can owe is known once that remedy is owed (`standing/recipes.py`), so it is never early."""
    for k, r in visit.on_outcome.items():
        recipe = None if r.hands_over is None else recipe_for(world, r.hands_over)
        if recipe is None or pool_owes(world, recipe):
            continue
        known_day, known_slot = _known_at(world.content, recipe)
        if (day, ORDER.index(slot)) < (known_day, ORDER.index(known_slot)):
            yield k, (recipe.id, f"known day {known_day} {known_slot.value}", f"comes day {day} {slot.value}")


def check_known(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """`owed_before_known` at `visits[i].on_outcome.<k>.hands_over` for a visit a played day places before the recipe of a
    remedy it can owe is known."""
    world = World(calendar, content)
    for i, v in enumerate(content.visits):
        for d in content.days.played:
            for slot in (s for s, beats in d.beats.items() if v.id in beats):
                yield from (Problem(f"visits[{i}].on_outcome.{k}.hands_over", "owed_before_known", detail)
                            for k, detail in _early(world, v, d.day, slot))


def pool_known(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """`owed_before_known` at `customers.pool[i].visit` for a pool visit the draw can bring (`off_on`) on a played customer
    day before the recipe of a remedy it can owe is known, the first such day named."""
    world = World(calendar, content)
    pool = content.customers
    for i, c in enumerate(() if pool is None else pool.pool):
        visit = content.visit_by_id.get(c.visit)
        early = () if visit is None else next((found for d in content.days.played for slot in d.customers
                                               if (c.seasons is None or calendar.facts(d.day).season in c.seasons)
                                               and c.visit not in off_on(world, d.day, None)
                                               for found in [tuple(_early(world, visit, d.day, slot))] if found), ())
        if early:
            yield Problem(f"customers.pool[{i}].visit", "owed_before_known", early[0][1])
