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
    lots: list[str]
    """The names of the goods the cart's lots bring on this day, in the calendar's order; empty on a day the cart does
    not come, or beyond today and the `CERTAIN_DAYS` after it, whose lots the calendar does not yet show."""


def _lots(world: engine.World, day: int) -> list[str]:
    names = {i.id: i.name for i in world.content.ingredients}
    return [names[x] for a in engine.arrivals_on(world, day) if a.by == "event" for x in a.ingredients]


def week_view(state: engine.State, world: engine.World) -> list[WeekDayView]:
    walk = engine.walk_day(state, world)
    owing = [] if engine.frozen(state) else list(state.ledger)
    villagers = {v.id: v.villager for v in world.content.visits}
    out: list[WeekDayView] = []
    for one in engine.week(state, world):
        walked = walk is not None and one.facts.day >= walk
        facts = replace(one.facts, events=(), feast=None, village_names=()) if walked else one.facts
        due = [] if walked else [person(world.content, villagers[o.visit]) for o in owing if o.due == one.facts.day]
        lots = [] if walked or one.facts.day > state.day + engine.CERTAIN_DAYS else _lots(world, one.facts.day)
        out.append(WeekDayView(day=day_shown(state, world, facts), played=one.played, due=due, lots=lots))
    return out
