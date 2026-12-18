"""Sourcing as the play routes show it: each way of bringing stock in whose supply comes now (the afternoon's herb bed
and cart, or a forager at the counter), with what it brings and when, what it takes in kind, its hours and what the
shop holds of each before and after."""

from pydantic import BaseModel

from typing import Literal

from ... import engine
from ...engine.supply.bed import grown, tended
from ...engine.supply.needs import held_for
from ..day_views import DayView, day_at
from .items import HoldingView, IngredientView, PersonView, PriceView, holding_view, person, price_view


class BringView(BaseModel):
    ingredient: IngredientView
    count: int
    """How many of it a `source` puts in stock now, after the sourcing's `cap`."""
    clipped: int
    """How many more it would bring but for the `cap`: they stay where they are. 0 when nothing is cut."""


class PayView(PriceView):
    """One thing a lot on the cart takes in payment, as the card names it."""

    said: str
    """The words the bought line says it in ("bottle", "sleep tea")."""
    held: int
    """How many the shop holds now; 0 means it cannot be chosen."""


class HeldForView(BaseModel):
    """One thing a sourcing takes that the shop holds no more of than the open promises needing it need between them
    (`engine/supply/needs.py`, `held_for`), and one of those promises: a payment named by no one never takes it."""

    item: PriceView
    villager: PersonView
    """Whose promise it is."""
    work: Literal["remedy", "forgetting", "waiting"]
    """What is promised: a remedy whose recipe takes `item`, a forgetting whose bundle binds it, or (`waiting`) `item`
    itself, a made remedy the villager is owed."""
    remedy: PriceView | None
    """The remedy promised, for `work` "remedy" and "waiting"; None for a forgetting."""


class SourcingView(BaseModel):
    """A way of bringing stock in without leaving the shop, open now."""

    id: str
    """What a `source` command names as `sourcing`."""
    name: str
    verb: str
    """The word on its button, authored with the sourcing."""
    comes_with: str | None
    """The calendar event it comes with, by its display name (the carter); None for the herb bed, which is always there,
    and for a forager."""
    brought_by: PersonView | None
    """The forager who brings it; None for the herb bed and the cart."""
    arrives: DayView | None
    """The day what it brings reaches stock, at that day's dawn, shown on the calendar; None when it comes at once."""
    hours: int
    """Hours of the slot a `source` spends: stated before the player commits, and exactly what it costs."""
    brings: list[BringView]
    """In content order."""
    cap: int | None
    """The most of each thing it brings the shop may hold (the herb shelf's three of each plant); None when it has no cap."""
    wants: list[PriceView]
    """What it takes one of, counter remedies or ingredients, the first the shop holds; empty when it takes nothing."""
    lot: bool
    """A lot on the cart today: the page draws it as a card with its payment choices, and a `source` may name one of `pays`."""
    bought: bool
    """A lot already bought today: the page offers it no Buy. False for anything else."""
    tended_this_week: bool | None
    """For the herb bed, which grows once a week from Monday: True when it was tended this week, so a `source` is
    refused until Monday; False while this week's growth waits to be picked. None for a sourcing that does not grow by
    the week."""
    pays: list[PayView]
    """For a lot, each thing it takes, in content order, with how many the shop holds; empty for anything else."""
    takeable: bool
    """A `source` command would be accepted now: the hours are left and, when it wants something, the shop holds one."""
    holdings: list[HoldingView]
    """Each brought ingredient (unless it `arrives` later), then each thing wanted, with what the shop holds now and
    after a `source`."""
    held_for: list[HeldForView]
    """Each of `wants` held for an open promise, with each such promise, in `wants` then ledger order; empty when none
    is. The pay picker names the promise under that choice, before the player commits to it."""
    held_back: bool
    """A `source` naming no payment is refused because every one of `wants` the shop holds is in `held_for`: the card
    says whose. False otherwise."""


def _sourcing_view(state: engine.State, world: engine.World, offer: engine.Offer) -> SourcingView:
    s = offer.sourcing
    ingredients = {i.id: i for i in world.content.ingredients}
    after = engine.apply(state, engine.Source(s.id), world) if offer.refused is None else state
    event = next((e.name for e in world.calendar.events if e.id == s.supply.ref), None) if s.supply.kind == "event" else None
    forager = person(world.content, s.supply.ref) if s.supply.kind == "forage" and s.supply.ref is not None else None
    lots = world.content.lots
    said = lots.said if lots is not None and s.supply.kind == "event" and s.supply.ref == lots.event else None
    pays = [] if said is None else [PayView(**price_view(world, r).model_dump(), said=said[r], held=state.held(r)) for r in s.wants]
    arrives = day_at(state, world, state.day + s.arrives_in_days) if s.arrives_in_days > 0 else None
    return SourcingView(
        id=s.id, name=s.name, verb=s.verb, comes_with=event, brought_by=forager, arrives=arrives, hours=s.hours,
        takeable=offer.refused is None, lot=said is not None, bought=said is not None and (s.id, state.day) in state.bought, pays=pays, cap=s.cap,
        tended_this_week=tended(world, s, state.bought, state.day) if s.supply.kind == "herb_bed" else None,
        brings=[BringView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon), count=n, clipped=whole - n)
                for (x, n), (_, whole) in zip(offer.brings, grown(world, s, state.bought, state.day), strict=True)],
        wants=(wants := [price_view(world, r) for r in s.wants]),
        holdings=[*(holding_view(state, after, world, x, "ingredient") for x, _ in s.brings if arrives is None),
                  *(holding_view(state, after, world, r.id, r.kind) for r in wants)],
        held_for=[held_for_view(world, r, o) for r in wants for o in held_for(state, world, r.id)],
        held_back=offer.refused == "held_for_promise")


def held_for_view(world: engine.World, item: PriceView, promise: engine.Open) -> HeldForView:
    villager = person(world.content, world.content.visit_by_id[promise.visit].villager)
    remedy = None if promise.owes is None else price_view(world, promise.owes)
    work = "forgetting" if promise.forgets is not None else "waiting" if promise.owes == item.id else "remedy"
    return HeldForView(item=item, villager=villager, work=work, remedy=remedy)


def sourcing_view(state: engine.State, world: engine.World) -> list[SourcingView]:
    return [_sourcing_view(state, world, o) for o in engine.offers(state, world)]
