"""The week strip as the play routes show it: the seven days from today, each played or passing as ending slot after slot
plays out (`engine.week`), with the commissions that fall due on it. The page draws the strip and works nothing out."""

from dataclasses import replace

from pydantic import BaseModel

from .... import engine
from ...counter_views import PersonView, person
from ...day_views import DayView, day_shown


class WeekDayView(BaseModel):
    """One day of the strip."""

    day: DayView
    """The day's date, village names and marks. From the walk's day on no event, feast or village name is shown: nothing
    comes once the shopkeeper walks into the marsh."""
    played: bool
    """Play lands on the day if each slot is ended in turn; false when the days pass without play. Today is played."""
    due: list[PersonView]
    """The villagers whose commissions are last servable on this day, in ledger order; none from the walk's day on."""


def lots_on(world: engine.World, day: int) -> list[str]:
    """The cart's goods on `day`: an event's arrivals but Bryony's picking, which no cart brings."""
    names = {i.id: i.name for i in world.content.ingredients}
    picking = None if world.content.picking is None else world.content.picking.event
    return [names[x] for a in engine.arrivals_on(world, day) if a.by == "event" and a.ref != picking for x in a.ingredients]


def cart_line(state: engine.State, world: engine.World) -> str | None:
    """The line under the strip: today's cart and its goods, else the next cart day in the strip's certain days and its
    goods; None when the cart is not coming in them or the world has no lots."""
    lots = world.content.lots
    walk = engine.walk_day(state, world)
    if lots is None:
        return None
    for one in engine.week(state, world)[: engine.CERTAIN_DAYS + 1]:
        goods = [] if walk is not None and one.facts.day >= walk else lots_on(world, one.facts.day)
        if goods:
            said = ", ".join(g.lower() for g in goods)
            return f"{lots.name} today: {said}." if one.facts.day == state.day else f"Next cart, {one.facts.weekday.capitalize()}: {said}."
    return None


def _without_picking(facts: engine.DayFacts, world: engine.World) -> engine.DayFacts:
    """`facts` with Bryony's picking left out: the strip names it no more once her walks have stopped."""
    gone = world.content.picking.event if world.content.picking else None
    names = {e.village_name for e in world.calendar.events if e.id == gone}
    return replace(facts, events=tuple(e for e in facts.events if e.id != gone),
                   village_names=tuple(n for n in facts.village_names if n not in names))


def week_view(state: engine.State, world: engine.World) -> list[WeekDayView]:
    walk = engine.walk_day(state, world)
    stopped = engine.picking_closed(state, world)
    owing = [] if engine.frozen(state) else list(state.ledger)
    villagers = {v.id: v.villager for v in world.content.visits}
    out: list[WeekDayView] = []
    for one in engine.week(state, world):
        walked = walk is not None and one.facts.day >= walk
        facts = replace(one.facts, events=(), feast=None, village_names=()) if walked else one.facts
        facts = _without_picking(facts, world) if stopped else facts
        due = [] if walked else [person(world.content, villagers[o.visit]) for o in owing if o.due == one.facts.day]
        out.append(WeekDayView(day=day_shown(state, world, facts), played=one.played, due=due))
    return out
