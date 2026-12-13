"""What the case's foot says of the squeeze (`engine/supply/squeeze.py`; docs/decisions/counter.md, "A promised remedy is
set aside, and collected"): another open promise waiting on the same input, and how few come before the later due day.
The words are the content's lines (`lots.squeeze*`), filled from the fields."""

from .... import engine
from ....engine.content.date_text import day_text
from ....engine.content.kinds.lots import Lots
from ....engine.supply.squeeze import Squeeze, squeeze
from ...line_views import LineView, line_view
from ..items import person

COUNTS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
"""A count of units in words, from one."""


def first_name(world: engine.World, visit: str) -> str:
    """The first name of the villager whose visit `visit` is."""
    return person(world.content, world.content.visit_by_id[visit].villager).name.split(" ")[0]


def good_name(world: engine.World, ingredient: str) -> str:
    """The ingredient's name as it sits inside a line, its first letter lower-cased."""
    name = next(i.name for i in world.content.ingredients if i.id == ingredient)
    return name[0].lower() + name[1:]


def _line(lots: Lots, found: Squeeze) -> str:
    many = found.units > 1
    if len(found.rivals) > 1:
        return lots.squeeze_others_many if many else lots.squeeze_others
    return lots.squeeze_many if many else lots.squeeze


def squeeze_line(state: engine.State, world: engine.World, remedy: str, due: int, visit: str) -> LineView | None:
    """The foot's line for a promise of `remedy` due on `due` taken on at `visit`, while it squeezes another (`squeeze`);
    None otherwise."""
    found, lots = squeeze(state, world, remedy, due, visit), world.content.lots
    if found is None or lots is None:
        return None
    count = COUNTS[found.units - 1] if found.units <= len(COUNTS) else str(found.units)
    when = day_text(engine.day_facts(state, world, found.last), engine.years_ahead(state, world, found.last))
    return line_view(world.content, _line(lots, found), state,
                     {"who": first_name(world, found.rivals[0]), "good": good_name(world, found.ingredient), "count": count, "due": when})
