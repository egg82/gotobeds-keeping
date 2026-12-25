"""The week strip as the play routes show it: the seven days from today, each played or passing as ending slot after slot
plays out (`engine.week`), with the commissions and the rings that fall due on it. The page draws the strip and works nothing out."""

from dataclasses import replace

from pydantic import BaseModel

from .... import engine
from ...counter_views import PersonView, person
from ...day_views import DayView, day_shown
from ...line_views import line_view
from .story import story_events


class WeekDayView(BaseModel):
    """One day of the strip."""

    day: DayView
    """The day's date, village names and marks. From the walk's day on no event, feast or village name is shown: nothing
    comes once the shopkeeper walks into the marsh. Once an ending is fixed no day shows an event or village name
    (`day_views.veiled`) and only today shows its feast: the ending's scenes are all that comes."""
    played: bool
    """Play lands on the day if each slot is ended in turn; false when the days pass without play. Today is played."""
    due: list[PersonView]
    """The villagers whose commissions are last servable on this day, in ledger order; none from the walk's day on."""
    last_day: bool
    """The day is the last any patron's work can be done, the day before the ending is decided (`endings.last_day`,
    Martinmas): the strip marks it with its feast's name. False from the walk's day on."""
    event: str | None
    """The name of the story event the day holds once the player knows of it ("Bryony's wedding"), from the content's
    `story_events` keyed on the beat that makes it public; None on any other day, from the walk's day on, and once an ending is fixed."""
    rings: list[str]
    """The week strip's labels (the ring's `strip`: "Ferry") of the rings whose last renewable night is this day, in wall
    order: a ring chosen to give way is not one; none from the walk's day on. The page shows each as "<label> due"."""


def lots_on(world: engine.World, day: int) -> list[str]:
    names = {i.id: i.name for i in world.content.ingredients}
    return [names[x] for a in engine.arrivals_on(world, day) if a.by == "event" for x in a.ingredients]


def cart_line(state: engine.State, world: engine.World) -> str | None:
    """The line under the strip: today's cart and its goods, else the next cart day in the strip's certain days and its
    goods; None when the cart is not coming in them, the world has no lots, or an ending is fixed."""
    lots = world.content.lots
    walk = engine.walk_day(state, world)
    if lots is None or engine.frozen(state):
        return None
    for day in range(state.day, state.day + engine.CERTAIN_DAYS + 1):
        goods = [] if walk is not None and day >= walk else lots_on(world, day)
        if goods:
            said = ", ".join(g.lower() for g in goods)
            weekday = engine.day_facts(state, world, day).weekday.capitalize()
            return f"{lots.name} today: {said}." if day == state.day else f"Next cart, {weekday}: {said}."
    return None


def coming_line(state: engine.State, world: engine.World) -> str | None:
    """The day label's line that sees the last day for work coming (`endings.coming`): from its `days` before that
    day through it; None before, after, once an ending is fixed, or once the walk is certain, which ends the year first."""
    endings = world.content.endings
    coming = None if endings is None else endings.coming
    if endings is None or coming is None or state.ending is not None or engine.walk_day(state, world) is not None:
        return None
    if not endings.last_day - coming.days <= state.day <= endings.last_day:
        return None
    return "".join(s.text for s in line_view(world.content, coming.line, state).spans)


def week_view(state: engine.State, world: engine.World) -> list[WeekDayView]:
    walk, frozen = engine.walk_day(state, world), engine.frozen(state)
    named = story_events(state, world)
    owing = [] if frozen else list(state.ledger)
    hung = [] if frozen else [h for h in state.wall if not h.let_lapse]
    strips = {r.id: r.strip for r in world.content.rings}
    villagers = {v.id: v.villager for v in world.content.visits}
    last = None if world.content.endings is None else world.content.endings.last_day
    out: list[WeekDayView] = []
    for one in engine.week(state, world):
        walked = walk is not None and one.facts.day >= walk
        story = None if walked or frozen else named.get(one.facts.day)
        unseen = walked or frozen and one.facts.day != state.day
        facts = replace(one.facts, events=(), feast=None, village_names=()) if unseen else one.facts
        due = [] if walked else [person(world.content, villagers[o.visit]) for o in owing if o.due == one.facts.day]
        rings = [] if walked else [strips[h.ring] for h in hung if engine.holds_through(world, h) == one.facts.day]
        out.append(WeekDayView(day=day_shown(state, world, facts), played=one.played, due=due, rings=rings,
                               event=None if story is None else story.name, last_day=not walked and one.facts.day == last))
    return out
