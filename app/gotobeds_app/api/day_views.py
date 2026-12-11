"""The calendar's day as the play routes show it. The page never shows a year, so none is here. `feast`,
`village_names` and `moon` mean the same on every model that has them."""

from pydantic import BaseModel

from .. import engine


class MarkView(BaseModel):
    id: str
    name: str
    hour: int | None
    """The hour of day (0-23) it happens at, when it has one."""


class DayView(BaseModel):
    """One day of the calendar, as a wait shows the days it passes."""

    day: int
    month: int
    day_of_month: int
    weekday: str
    """Lower-case English name, "monday" to "sunday"."""
    years_ahead: int
    """How many game years after today the date falls: 1 is "next year". The page words every shown date through
    this, so a date in a later year says so. 0 for today and past days."""
    feast: MarkView | None
    village_names: list[str]
    moon: str | None
    """"new", "waxing_crescent", "first_quarter", "waxing_gibbous", "full", "waning_gibbous", "last_quarter" or
    "waning_crescent"; None where the moon is unknown (never guessed)."""
    events: list[MarkView]
    closed: list[str]
    """Slots the calendar closes that day: "morning", "afternoon", "night"."""
    season: str | None
    """The calendar's id for the season the day falls in ("winter", "thaw", "green", "harvest")."""
    weather: str | None
    """The calendar's id for the day's weather ("fog", "rain", "snow"); None for an ordinary day."""


def mark(m: engine.Mark | None) -> MarkView | None:
    return None if m is None else MarkView(id=m.id, name=m.name, hour=m.hour)


def day_view(facts: engine.DayFacts, years_ahead: int) -> DayView:
    """`years_ahead` is `engine.years_ahead` for the day, from the state the page is shown: there is no default, so a view
    that words a day has to say how far ahead it is."""
    return DayView(day=facts.day, month=facts.month, day_of_month=facts.day_of_month, weekday=facts.weekday,
                   years_ahead=years_ahead,
                   feast=mark(facts.feast), village_names=list(facts.village_names),
                   moon=None if facts.moon is None else facts.moon.value,
                   events=[MarkView(id=e.id, name=e.name, hour=e.hour) for e in facts.events],
                   closed=[s.value for s in facts.closed], season=facts.season, weather=facts.weather)


def day_at(state: engine.State, world: engine.World, day: int) -> DayView:
    """Game day `day` as the save plays it (`engine.day_facts`), with how far ahead of the save's today it falls."""
    return day_view(engine.day_facts(state, world, day), engine.years_ahead(state, world, day))


def mark_day(state: engine.State, world: engine.World) -> DayView | None:
    """The day of the next reading of the water mark, the one `sticks_mark` is about; None when no reading comes."""
    day = engine.next_reading(state, world)
    return None if day is None else day_at(state, world, day)


def day_shown(state: engine.State, world: engine.World, facts: engine.DayFacts) -> DayView:
    """Facts a preview already worked out, as the page shows them from `state`."""
    return day_view(facts, engine.years_ahead(state, world, facts.day))
