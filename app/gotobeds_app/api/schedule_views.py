"""The wall calendar's schedule as the play routes show it, built from the engine's `schedule`. Certain days and rumoured
days are separate kinds: a rumoured day has no arrivals field, so nothing on it can be read as a promise."""

from dataclasses import replace
from typing import Literal

from pydantic import BaseModel

from .. import engine
from .counter_views import IngredientView, PersonView, person
from .day_views import DayView, day_shown
from .line_views import LineView, line_view


class ArrivalView(BaseModel):
    """Something that comes to the shop on a certain day: a calendar event's goods, a placed trade visitor's offer, or
    what the player asked a forager for."""

    by: Literal["event", "visit", "forage"]
    ref: str
    """The calendar event id, the trade visit id, or the forager's villager id."""
    name: str
    """The event's name, or the visitor's or forager's name."""
    who: PersonView | None
    """The trade visitor or the forager; None for an event."""
    ingredients: list[IngredientView]
    wanted_by: list[PersonView]
    """Whose owed commissions, due that day or later, this can supply: their villagers, in ledger order."""


class RumourView(BaseModel):
    """Something said about a later day. Never a promise: it may not happen."""

    id: str
    line: LineView
    icon: str | None
    """A sprite id among the cut icons, or None."""


class SupplyDayView(BaseModel):
    """A day whose supply is certain (today and the next `CERTAIN_DAYS`, or the whole week once the walk is set):
    everything on it comes true. The walk's day and the days after it carry no event or feast."""

    day: DayView
    arrivals: list[ArrivalView]
    expected: list[PersonView]
    """Who comes to the counter that day, as content places them."""
    rumours: list[RumourView]
    """What was said of the day before it turned certain, kept until the day is today; still told, never a promise."""
    walk: bool
    """The shopkeeper walks into the marsh at this day's dawn: the last years are paid, so this day and every one after
    it bring nothing and expect no one."""


class RumourDayView(BaseModel):
    """A day past the certain ones: only what is said of it, and who content places at the counter."""

    day: DayView
    rumours: list[RumourView]
    """Empty when nothing is said of the day."""
    expected: list[PersonView]


class ScheduleView(BaseModel):
    """The week from today: `certain` is today and the next two days, `rumoured` the four after, each in day order."""

    certain: list[SupplyDayView]
    rumoured: list[RumourDayView]


def _arrival(world: engine.World, state: engine.State, a: engine.Arrival) -> ArrivalView:
    content = world.content
    ingredients = {i.id: i for i in content.ingredients}
    villager_of = {o.visit: next(v.villager for v in content.visits if v.id == o.visit) for o in state.ledger}
    by: Literal["event", "visit", "forage"] = "event" if a.by == "event" else "forage" if a.by == "forage" else "visit"
    if by == "event":
        name, who = next(e.name for e in world.calendar.events if e.id == a.ref), None
    else:
        who = person(content, a.ref if by == "forage" else next(v.villager for v in content.visits if v.id == a.ref))
        name = who.name
    goods = [IngredientView(id=i, name=ingredients[i].name, icon=ingredients[i].icon) for i in a.ingredients]
    return ArrivalView(by=by, ref=a.ref, name=name, who=who, ingredients=goods,
                       wanted_by=[person(content, villager_of[v]) for v in a.wanted_by])


def _rumour(content: engine.Content, state: engine.State, rumour_id: str) -> RumourView:
    r = next(r for r in content.rumours if r.id == rumour_id)
    return RumourView(id=r.id, line=line_view(content, r.line, state), icon=r.icon)


def schedule_view(state: engine.State, world: engine.World) -> ScheduleView:
    plan = engine.schedule(state, world)
    content = world.content
    walk = engine.walk_day(state, world)
    def still(day: int) -> bool:
        """Nothing is forecast for a day after today once an ending is fixed: none of it will come."""
        return engine.frozen(state) and day > state.day

    def facts(day: int) -> engine.DayFacts:
        shown = engine.day_facts(state, world, day)
        return replace(shown, events=(), feast=None) if still(day) or (walk is not None and day >= walk) else shown

    def shown(day: int) -> DayView:
        return day_shown(state, world, facts(day))
    certain = [SupplyDayView(day=shown(d.day), arrivals=[_arrival(world, state, a) for a in d.arrivals if not still(d.day)],
                             expected=[person(content, v) for v in d.expected if not still(d.day)],
                             rumours=[_rumour(content, state, r) for r in d.rumours if not still(d.day)],
                             walk=d.walk) for d in plan.certain]
    rumoured = [RumourDayView(day=shown(d.day), rumours=[_rumour(content, state, r) for r in d.rumours if not still(d.day)],
                              expected=[person(content, v) for v in d.expected if not still(d.day)]) for d in plan.rumoured]
    return ScheduleView(certain=certain, rumoured=rumoured)
