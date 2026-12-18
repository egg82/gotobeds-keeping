"""Where an ingredient comes from and when, from its `from` in the content (`Ingredient.supplies`), and what a remedy
needs as such ingredients: the one shape a stood-down make, an owed note and a visit's card all say it in."""

from typing import Literal

from pydantic import BaseModel

from ... import engine
from ...engine.supply.bed import tended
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
    tended_this_week: bool | None
    """For the herb bed, the sourcing's own `tended_this_week`: True when the bed was picked this week, so the page says
    "from Monday" in place of "afternoons". None for any other kind, and for a bed no sourcing brings the ingredient from."""


class NeedView(BaseModel):
    """An ingredient a remedy's recipe takes, how many, how many more the shop needs, and every way it reaches the shop."""

    ingredient: IngredientView
    count: int
    """How many the recipe takes."""
    short: int
    """How many more than the shop holds now: 0 when the stock covers it (the page says "uses"), else what it lacks (the
    page says "needs")."""
    sources: list[SourceView]
    """In the order the ingredient's content lists them; empty when nothing brings it in."""


def _source(state: engine.State, world: engine.World, ingredient: str, supply: engine.Supply) -> SourceView:
    if supply.kind == "event":
        event = next(e for e in world.calendar.events if e.id == supply.ref)
        days: list[Weekday] = [WEEKDAYS[d] for d in sorted(event.when.weekdays)]
        return SourceView(kind="event", name=event.name, who=None, slot="afternoon", weekdays=days, tended_this_week=None)
    if supply.kind in ("trade", "forage"):
        kind: Literal["trade", "forage"] = "trade" if supply.kind == "trade" else "forage"
        return SourceView(kind=kind, name=None, who=person(world.content, supply.ref or ""), slot=None, weekdays=[], tended_this_week=None)
    bed = next((s for s in world.content.sourcing if s.supply.kind == "herb_bed" and any(x == ingredient for x, _ in s.brings)), None)
    return SourceView(kind="herb_bed", name=None, who=None, slot="afternoon", weekdays=[],
                      tended_this_week=None if bed is None else tended(world, bed, state.bought, state.day))


def need_views(state: engine.State, world: engine.World, items: tuple[tuple[str, int], ...]) -> list[NeedView]:
    """Each (ingredient id, count) of `items`, with how many more `state` needs of it and where it comes from."""
    ingredients = {i.id: i for i in world.content.ingredients}
    short = dict(engine.short_of(state, items))
    return [NeedView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon), count=n,
                     short=short.get(x, 0), sources=[_source(state, world, x, s) for s in ingredients[x].supplies]) for x, n in items]


def inputs_for(state: engine.State, world: engine.World, remedy: str) -> list[NeedView]:
    """The inputs of the recipe that makes `remedy`, in its order, each with what the shop lacks now; empty when no
    recipe makes it."""
    recipe = engine.recipe_for(world, remedy)
    return [] if recipe is None else need_views(state, world, recipe.inputs)
