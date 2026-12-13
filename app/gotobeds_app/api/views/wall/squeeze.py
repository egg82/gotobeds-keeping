"""What the case's foot and a wall note say of the squeeze (`engine/supply/squeeze.py`; docs/decisions/counter.md, "A
promised remedy is set aside, and collected"): another open promise waiting on the same input, and how few come before
the later due day. The words are the content's lines (`lots.squeeze*`, `lots.needed_too`), filled from the fields."""

from pydantic import BaseModel

from .... import engine
from ....engine.content.date_text import day_text
from ....engine.content.kinds.lots import Lots
from ....engine.supply.squeeze import Squeeze, squeeze
from ...line_views import LineView, line_view
from ..items import IngredientView, PersonView, person

COUNTS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
"""A count in words, from one; above twelve, digits."""


def count_text(n: int) -> str:
    """`n`, from one, in words up to twelve and in digits above."""
    return COUNTS[n - 1] if n <= len(COUNTS) else str(n)


def first_name(world: engine.World, visit: str) -> str:
    """The first name of the villager whose visit `visit` is."""
    return person(world.content, world.content.visit_by_id[visit].villager).name.split(" ")[0]


def good_name(world: engine.World, ingredient: str) -> str:
    """The ingredient's name as it sits inside a line, its first letter lower-cased."""
    name = next(i.name for i in world.content.ingredients if i.id == ingredient)
    return name[0].lower() + name[1:]


def foot_line(lots: Lots, found: Squeeze) -> str:
    """The id of the foot's line for `found`: one rival or several, one unit coming or more."""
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
    count = count_text(found.units)
    when = day_text(engine.day_facts(state, world, found.last), engine.years_ahead(state, world, found.last))
    return line_view(world.content, foot_line(lots, found), state,
                     {"who": first_name(world, found.rivals[0]), "good": good_name(world, found.ingredient), "count": count, "due": when})


class SqueezeView(BaseModel):
    """Another open promise needing an input of this one's recipe, while fewer of it are held and come before the later
    due day than they need between them."""

    ingredient: IngredientView
    villager: PersonView
    """The first other promise's villager, in ledger order."""
    line: LineView
    """What the note's line for `ingredient` ends with, after " · ", naming the other promises in ledger order: "Wilf's
    needs it too", "Wilf's and Ivy's need it too", "Wilf's and two others need it too"."""


def squeeze_view(state: engine.State, world: engine.World, remedy: str, due: int, visit: str) -> SqueezeView | None:
    """The squeeze on the note of the promise for `visit`, owing `remedy` by `due`; None when there is none."""
    found, lots = squeeze(state, world, remedy, due, visit), world.content.lots
    if found is None or lots is None:
        return None
    who = person(world.content, world.content.visit_by_id[found.rivals[0]].villager)
    one = next(i for i in world.content.ingredients if i.id == found.ingredient)
    return SqueezeView(ingredient=IngredientView(id=one.id, name=one.name, icon=one.icon), villager=who,
                       line=_needed_too(state, world, lots, found.rivals))


def _needed_too(state: engine.State, world: engine.World, lots: Lots, rivals: tuple[str, ...]) -> LineView:
    who = first_name(world, rivals[0])
    if len(rivals) == 1:
        return line_view(world.content, lots.needed_too, state, {"who": who})
    if len(rivals) == 2:
        return line_view(world.content, lots.needed_too_two, state, {"who": who, "other": first_name(world, rivals[1])})
    return line_view(world.content, lots.needed_too_others, state, {"who": who, "count": count_text(len(rivals) - 1)})
