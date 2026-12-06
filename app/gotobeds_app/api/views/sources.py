"""Where an ingredient comes from and when, from its `from` in the content (`Ingredient.supplies`), and what a remedy
needs as such ingredients: the one shape a stood-down make, an owed note and a visit's card all say it in."""

from typing import Literal

from pydantic import BaseModel

from ... import engine
from .items import IngredientView, PersonView, person


Weekday = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
WEEKDAYS: tuple[Weekday, ...] = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
"""By the calendar's weekday number, 0 for Monday (`engine.calendar.WEEKDAYS`, typed for the schema)."""


class SourceView(BaseModel):
    """One way an ingredient reaches the shop, as its content says."""

    kind: Literal["herb_bed", "event", "trade", "forage"]
    """Ebba's herb bed; a calendar event's goods (the carter); a villager who trades it at the counter; a forager asked
    for it while they are at the counter."""
    name: str | None
    """The event's name for an event; None for the herb bed, and for a trade or forage, which name `who`."""
    who: PersonView | None
    """The villager who trades or forages it; None for the herb bed and an event."""
    slot: Literal["afternoon"] | None
    """The slot it is brought in: the afternoon for the herb bed and an event (their sourcing is the afternoon's); None
    for a trade or forage, which come with their villager."""
    weekdays: list[Weekday]
    """The weekdays an event comes on, in week order, as the calendar has them; empty for any other kind, and for an
    event the calendar places by date."""


class NeedView(BaseModel):
    """An ingredient a remedy needs, how many, and every way it reaches the shop."""

    ingredient: IngredientView
    count: int
    """How many: what the recipe takes, or, where the field says so, how many more than the shop holds."""
    sources: list[SourceView]
    """In the order the ingredient's content lists them; empty when nothing brings it in."""


def _source(world: engine.World, supply: engine.Supply) -> SourceView:
    if supply.kind == "event":
        event = next(e for e in world.calendar.events if e.id == supply.ref)
        days: list[Weekday] = [WEEKDAYS[d] for d in sorted(event.when.weekdays)]
        return SourceView(kind="event", name=event.name, who=None, slot="afternoon", weekdays=days)
    if supply.kind in ("trade", "forage"):
        kind: Literal["trade", "forage"] = "trade" if supply.kind == "trade" else "forage"
        return SourceView(kind=kind, name=None, who=person(world.content, supply.ref or ""), slot=None, weekdays=[])
    return SourceView(kind="herb_bed", name=None, who=None, slot="afternoon", weekdays=[])


def need_views(world: engine.World, items: tuple[tuple[str, int], ...]) -> list[NeedView]:
    """Each (ingredient id, count) of `items` with where it comes from."""
    ingredients = {i.id: i for i in world.content.ingredients}
    return [NeedView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon), count=n,
                     sources=[_source(world, s) for s in ingredients[x].supplies]) for x, n in items]


def missing_for(state: engine.State, world: engine.World, remedy: str) -> list[NeedView]:
    """What the shop lacks to make `remedy` now: its recipe's inputs held fewer times than it takes, each with how many
    more. Empty when the stock covers it, or when no recipe makes it."""
    recipe = engine.recipe_for(world, remedy)
    return [] if recipe is None else need_views(world, engine.short_of(state, recipe.inputs))
