"""The afternoon's sourcing as the play routes show it: each way of bringing stock in whose supply comes today, with
what it brings, what it takes in kind, its hours and what the shop holds of each before and after."""

from pydantic import BaseModel

from .. import engine
from .item_views import CounterRemedyView, HoldingView, IngredientView, holding_view


class BringView(BaseModel):
    ingredient: IngredientView
    count: int
    """How many of it a `source` puts in stock."""


class SourcingView(BaseModel):
    """A way of bringing stock in without leaving the shop, open this afternoon."""

    id: str
    """What a `source` command names as `sourcing`."""
    name: str
    comes_with: str | None
    """The calendar event it comes with, by its display name (the carter); None for the herb bed, which is always there."""
    hours: int
    """Hours of the slot a `source` spends: stated before the player commits, and exactly what it costs."""
    brings: list[BringView]
    """In content order."""
    wants: list[CounterRemedyView]
    """The counter remedies it takes one of, the first the shop holds; empty when it takes nothing."""
    takeable: bool
    """A `source` command would be accepted now: the hours are left and, when it wants something, the shop holds one."""
    holdings: list[HoldingView]
    """Each brought ingredient, then each wanted remedy, with what the shop holds now and after a `source`."""


def _sourcing_view(state: engine.State, world: engine.World, offer: engine.Offer) -> SourcingView:
    s = offer.sourcing
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    after = engine.apply(state, engine.Source(s.id), world) if offer.refused is None else state
    event = next((e.name for e in world.calendar.events if e.id == s.supply.ref), None) if s.supply.kind == "event" else None
    return SourcingView(
        id=s.id, name=s.name, comes_with=event, hours=s.hours, takeable=offer.refused is None,
        brings=[BringView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon), count=n)
                for x, n in s.brings],
        wants=[CounterRemedyView(id=r, name=remedies[r].name) for r in s.wants],
        holdings=[*(holding_view(state, after, world, x, "ingredient") for x, _ in s.brings),
                  *(holding_view(state, after, world, r, "remedy") for r in s.wants)])


def sourcing_view(state: engine.State, world: engine.World) -> list[SourcingView]:
    return [_sourcing_view(state, world, o) for o in engine.offers(state, world)]
