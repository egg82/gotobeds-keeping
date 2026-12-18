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


def unmet_for(state: engine.State, world: engine.World) -> engine.Unmet | None:
    """The names the Assessor's calendar event goes by while the scene that introduces him has not been seen (`assessor.json`,
    `unmet`); None once it has, or when the content gives none."""
    law = world.content.assessor
    return None if law is None or law.unmet is None or (law.unmet.until, "seen") in state.results else law.unmet


def event_name(state: engine.State, world: engine.World, event: str, name: str) -> str:
    """`name`, a calendar event's own, as the page may say it: the Assessor's, before the player has met him, is his `unmet` one."""
    unmet, law = unmet_for(state, world), world.content.assessor
    return unmet.name if unmet is not None and law is not None and event == law.visits_on else name


def veiled(state: engine.State, world: engine.World, view: DayView) -> DayView:
    """`view` with the Assessor's event and village name in his `unmet` words, until the player has met him; with no event
    or village name at all once an ending is fixed, when no visit or event comes (the one rule for every day the page shows)."""
    if engine.frozen(state):
        return view.model_copy(update={"events": [], "village_names": []})
    unmet, law = unmet_for(state, world), world.content.assessor
    if unmet is None or law is None:
        return view
    village = next((e.village_name for e in world.calendar.events if e.id == law.visits_on), None)
    return view.model_copy(update={
        "events": [e.model_copy(update={"name": unmet.name}) if e.id == law.visits_on else e for e in view.events],
        "village_names": [unmet.village_name if n == village else n for n in view.village_names]})


def day_at(state: engine.State, world: engine.World, day: int) -> DayView:
    """Game day `day` as the save plays it (`engine.day_facts`), with how far ahead of the save's today it falls."""
    return veiled(state, world, day_view(engine.day_facts(state, world, day), engine.years_ahead(state, world, day)))


def mark_day(state: engine.State, world: engine.World) -> DayView | None:
    """The day of the next reading of the water mark, the one `sticks_mark` is about; None when no reading comes."""
    day = engine.next_reading(state, world)
    return None if day is None else day_at(state, world, day)


def day_shown(state: engine.State, world: engine.World, facts: engine.DayFacts) -> DayView:
    """Facts a preview already worked out, as the page shows them from `state`."""
    return veiled(state, world, day_view(facts, engine.years_ahead(state, world, facts.day)))
