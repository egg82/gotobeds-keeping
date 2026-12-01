"""The calendar: an immutable value built from content data (`calendar_from_data`), passed to the engine explicitly.
It lays game days onto real dates (7-day weeks, real months) and says what each day holds. A year is never part of
a day's facts, so none can reach the page."""

from dataclasses import dataclass
from datetime import date, timedelta
from functools import cached_property

from .day import Slot
from .moon import Moon, MoonTable
from .water import Water
from .when import When

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

SEARCH_DAYS = 400
"""How far ahead `next_start` looks: a yearly rule recurs inside it; a moveable one with dates further out is not found."""


@dataclass(frozen=True)
class Mark:
    """A feast or an event as a day shows it. `id` is what behaviour keys on; `name` is display text."""

    id: str
    name: str
    hour: int | None = None
    """The hour of day (0-23) an event happens at, when it has one."""


@dataclass(frozen=True)
class Feast:
    id: str
    name: str
    when: When


@dataclass(frozen=True)
class Event:
    id: str
    name: str
    when: When
    village_name: str | None = None
    """Shown beside the weekday on the days it holds ("Thu · Cobb")."""
    hour: int | None = None
    closes: frozenset[Slot] = frozenset()
    """Slots that are closed on the days it holds."""
    closes_in_ending: str | None = None
    """When set, `closes` applies only in the ending with this id (`Calendar.facts(day, ending=...)`); otherwise every year."""
    closes_after: str | None = None
    """With `closes_in_ending`: the id of the feast the ending plays at. The closure holds only on days after its first
    day, so the years before the ending can play are ordinary ones."""


@dataclass(frozen=True)
class Spell:
    """A season or a kind of weather and the days it holds. `id` is what behaviour keys on."""

    id: str
    when: When


@dataclass(frozen=True)
class DayFacts:
    day: int
    month: int
    day_of_month: int
    weekday: str
    """Lower-case English name, "monday" to "sunday"."""
    feast: Mark | None
    """The first listed feast that holds that day, or None."""
    village_names: tuple[str, ...]
    """The `village_name` of each event that holds, in the order the data lists them."""
    moon: Moon | None
    """None when the moon table does not reach the day."""
    events: tuple[Mark, ...]
    """Every event that holds, in the order the data lists them."""
    closed: tuple[Slot, ...]
    """Slots the calendar closes that day, in slot order."""
    season: str | None = None
    """The id of the first listed season that holds that day; the data lists seasons that cover the whole year."""
    weather: str | None = None
    """The id of the first listed weather that holds that day, or None for an ordinary one. Content data, never chance."""


@dataclass(frozen=True)
class Calendar:
    first_day: date
    feasts: tuple[Feast, ...] = ()
    events: tuple[Event, ...] = ()
    moon: MoonTable = MoonTable()
    seasons: tuple[Spell, ...] = ()
    weather: tuple[Spell, ...] = ()
    water: Water | None = None
    """The water at the landing post; None when the data gives none, and then nothing is chalked."""

    def date_of(self, day: int) -> date:
        """The date of game day `day` (1 is `first_day`). Only used to lay out weekdays and months."""
        return self.first_day + timedelta(days=day - 1)

    @cached_property
    def _facts(self) -> dict[tuple[int, str | None], DayFacts]:
        """Facts already worked out, by day and ending: the calendar never changes, and a sim asks for the same days
        thousands of times."""
        return {}

    @cached_property
    def _starts(self) -> dict[tuple[int, str], int | None]:
        return {}

    def facts(self, day: int, ending: str | None = None) -> DayFacts:
        """The day's facts; `ending` is the id of the ending being played, which switches on the closures keyed to it."""
        key = (day, ending)
        known = self._facts.get(key)
        if known is None:
            known = self._facts[key] = self._work_out(day, ending)
        return known

    def _work_out(self, day: int, ending: str | None) -> DayFacts:
        on = self.date_of(day)
        held = [e for e in self.events if e.when.holds(on)]
        feast = next((Mark(f.id, f.name) for f in self.feasts if f.when.holds(on)), None)
        closed = frozenset(s for e in held if self._closes(e, day, ending) for s in e.closes)
        return DayFacts(
            day=day, month=on.month, day_of_month=on.day, weekday=WEEKDAYS[on.weekday()], feast=feast,
            village_names=tuple(e.village_name for e in held if e.village_name is not None), moon=self.moon.on(on),
            events=tuple(Mark(e.id, e.name, e.hour) for e in held),
            closed=tuple(s for s in Slot if s in closed),
            season=next((s.id for s in self.seasons if s.when.holds(on)), None),
            weather=next((w.id for w in self.weather if w.when.holds(on)), None),
        )

    def _closes(self, event: Event, day: int, ending: str | None) -> bool:
        """Whether `event`'s closure holds on `day` in `ending`: unkeyed ones always; a keyed one only in its ending, and
        only once the feast it plays at has first come round."""
        if event.closes_in_ending is None:
            return True
        if event.closes_in_ending != ending:
            return False
        return event.closes_after is None or day > (self.next_start(0, event.closes_after) or 0)

    def next_on(self, day: int, month: int, day_of_month: int) -> int:
        """The first game day on or after `day` whose date is that month and day (never 29 February)."""
        on = self.date_of(day)
        target = date(on.year, month, day_of_month)
        if target < on:
            target = date(on.year + 1, month, day_of_month)
        return day + (target - on).days

    def is_closed(self, day: int, slot: Slot, ending: str | None = None) -> bool:
        return slot in self.facts(day, ending).closed

    @property
    def endings(self) -> tuple[str | None, ...]:
        """Each way the calendar can run: the ordinary one (None) and every ending a closure is keyed to, so a check
        over closed slots covers them all."""
        return (None, *sorted({e.closes_in_ending for e in self.events if e.closes_in_ending}))

    def knows(self, target: str) -> bool:
        return any(x.id == target for x in (*self.feasts, *self.events))

    def next_start(self, day: int, target: str) -> int | None:
        """The first game day after `day` on which the feast or event `target` begins a run (holds, and did not
        hold the day before), looking `SEARCH_DAYS` ahead; None if there is none or `target` is not known."""
        key = (day, target)
        if key not in self._starts:
            rule = next((x.when for x in (*self.feasts, *self.events) if x.id == target), None)
            self._starts[key] = None if rule is None else next(
                (d for d in range(day + 1, day + 1 + SEARCH_DAYS) if rule.starts(self.date_of(d))), None)
        return self._starts[key]
