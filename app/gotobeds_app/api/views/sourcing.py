"""Sourcing as the play routes show it: each way of bringing stock in whose supply comes now (the afternoon's herb bed
and cart, or a forager at the counter), with what it brings and when, what it takes in kind, its hours and what the
shop holds of each before and after."""

from pydantic import BaseModel

from ... import engine
from ..day_views import DayView, day_view
from .items import CounterRemedyView, HoldingView, IngredientView, holding_view


class BringView(BaseModel):
    ingredient: IngredientView
    count: int
    """How many of it a `source` puts in stock."""


class SourcingView(BaseModel):
    """A way of bringing stock in without leaving the shop, open now."""

    id: str
    """What a `source` command names as `sourcing`."""
    name: str
    comes_with: str | None
    """The calendar event it comes with, by its display name (the carter); None for the herb bed, which is always there,
    and for a forager."""
    brought_by: str | None
    """The forager who brings it, by display name; None for the herb bed and the cart."""
    arrives: DayView | None
    """The day what it brings reaches stock, at that day's dawn, shown on the calendar; None when it comes at once."""
    hours: int
    """Hours of the slot a `source` spends: stated before the player commits, and exactly what it costs."""
    brings: list[BringView]
    """In content order."""
    wants: list[CounterRemedyView]
    """The counter remedies it takes one of, the first the shop holds; empty when it takes nothing."""
    takeable: bool
    """A `source` command would be accepted now: the hours are left and, when it wants something, the shop holds one."""
    holdings: list[HoldingView]
    """Each brought ingredient (unless it `arrives` later), then each wanted remedy, with what the shop holds now and
    after a `source`."""


def _sourcing_view(state: engine.State, world: engine.World, offer: engine.Offer) -> SourcingView:
    s = offer.sourcing
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    after = engine.apply(state, engine.Source(s.id), world) if offer.refused is None else state
    event = next((e.name for e in world.calendar.events if e.id == s.supply.ref), None) if s.supply.kind == "event" else None
    forager = next((v.name for v in world.content.villagers if v.id == s.supply.ref), None) if s.supply.kind == "forage" else None
    arrives = day_view(engine.day_facts(state, world, state.day + s.arrives_in_days)) if s.arrives_in_days > 0 else None
    return SourcingView(
        id=s.id, name=s.name, comes_with=event, brought_by=forager, arrives=arrives, hours=s.hours,
        takeable=offer.refused is None,
        brings=[BringView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon), count=n)
                for x, n in s.brings],
        wants=[CounterRemedyView(id=r, name=remedies[r].name) for r in s.wants],
        holdings=[*(holding_view(state, after, world, x, "ingredient") for x, _ in s.brings if arrives is None),
                  *(holding_view(state, after, world, r, "remedy") for r in s.wants)])


def sourcing_view(state: engine.State, world: engine.World) -> list[SourcingView]:
    return [_sourcing_view(state, world, o) for o in engine.offers(state, world)]
