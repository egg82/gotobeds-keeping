"""The calendar: an immutable value built from content data (`calendar_from_data`), passed to the engine explicitly.
It lays game days onto real dates (7-day weeks, real months) and says what each day holds. A year is never part of
a day's facts, so none can reach the page.

`Calendar` is an immutable value built from content data by `calendar_from_data(data)` (format and
`CalendarFormatError(where, reason)`: `calendar_parse.py`; the app's data file and loader: `gotobeds_app.content`).
It is passed to `new_game`, `apply` and `replay` explicitly; the engine holds no calendar of its own, and replaying a log
under a different calendar may give a different state or a refusal. Game day 1 is `calendar.first_day`; later days are
consecutive real dates (7-day weeks, real months), and no date ends the game. A year is never part of what a day reports.

`calendar.facts(day) -> DayFacts` is a pure function of the calendar and the day number (>= 1). Its fields: `day`,
`month`, `day_of_month`, `weekday` ("monday" to "sunday", lower case), `feast` (a `Mark(id, name, hour)` or None: the
first listed feast whose rule holds that date), `village_names` (the `village_name` of every event that holds, in data
order, events without one adding nothing), `events` (a `Mark` for every event that holds, in data order), `closed`
(the slots the calendar closes that day, in slot order), `moon`, `season` (the id of the first listed season that
holds, the data covering the whole year) and `weather` (the id of the first listed weather that holds, or None).

A feast or event holds on a date when its rule matches: a weekday, a yearly month-day range (inclusive, repeating
every year), or an explicit date. Ids are unique across feasts and events together.

`moon` is a `Moon` or None. On a principal phase date (new, first_quarter, full, last_quarter, as listed in the data)
it is that phase; on the dates between two listed phases it is the one after the earlier: waxing_crescent after new,
waxing_gibbous after first_quarter, waning_gibbous after full, waning_crescent after last_quarter. Before the first
listed date or after the last it is None (unknown), never extrapolated. With no phases listed it is always None."""

from bisect import bisect_right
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
    played: bool = False
    """Every day it holds before the ending day is a played day, which the content checks hold
    (docs/decisions/days.md, "Every played day is worth playing")."""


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
    def _starts(self) -> dict[str, tuple[When | None, int, int, list[int]]]:
        """Per feast or event id, its rule (None if unknown) and the days from the first to the last given on which it
        begins a run, worked out so far."""
        return {}

    @cached_property
    def _within(self) -> dict[tuple[int, str, int, int], bool]:
        """Answers of `within` already worked out."""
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

    def knows(self, target: str) -> bool:
        return any(x.id == target for x in (*self.feasts, *self.events))

    def within(self, day: int, target: str, first: int, last: int) -> bool:
        """Whether `day` falls `first` to `last` days (inclusive, negative for before) from a day the feast or event
        `target` begins a run; False if `target` is not known."""
        key = (day, target, first, last)
        known = self._within.get(key)
        if known is None:
            rule = next((x.when for x in (*self.feasts, *self.events) if x.id == target), None)
            known = self._within[key] = rule is not None and any(
                rule.starts(self.date_of(d)) for d in range(day - last, day - first + 1))
        return known

    def next_start(self, day: int, target: str) -> int | None:
        """The first game day after `day` on which the feast or event `target` begins a run (holds, and did not
        hold the day before), looking `SEARCH_DAYS` ahead; None if there is none or `target` is not known."""
        if target not in self._starts:
            self._starts[target] = (next((x.when for x in (*self.feasts, *self.events) if x.id == target), None), day + 1, day, [])
        rule, first, done, days = self._starts[target]
        if rule is None:
            return None
        last = day + SEARCH_DAYS
        if day + 1 < first:
            first, done, days = day + 1, day, []
        days.extend(d for d in range(done + 1, last + 1) if rule.starts(self.date_of(d)))
        self._starts[target] = (rule, first, max(done, last), days)
        i = bisect_right(days, day)
        return days[i] if i < len(days) and days[i] <= last else None
