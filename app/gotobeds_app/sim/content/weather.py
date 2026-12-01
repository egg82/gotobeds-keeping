"""The story's weather rules, checked over the shipped calendar's days: the first two weeks are fog but for day 7, the
first clear morning; rain only in spring and autumn, snow only in February and late November; no clear day from
Martinmas week to the end of winter. A clear day is one with no weather (`DayFacts.weather` is None)."""

from datetime import timedelta

from gotobeds_app.engine import Calendar

from ..violation import WEATHER_STORY, Violation

FIRST_CLEAR_DAY = 7
FOG_WEEKS_DAYS = 14
DAYS_CHECKED = 3 * 366
RAIN_MONTHS = frozenset({3, 4, 5, 9, 10, 11})
LATE_NOVEMBER_FROM = 20
FOG_DEFAULT_NOVEMBER_FROM = 11
"""From Martinmas to the end of February fog is the fen's default and no day is clear."""


def _in_fog_default(month: int, day: int) -> bool:
    return month in (12, 1, 2) or (month == 11 and day >= FOG_DEFAULT_NOVEMBER_FROM)


def check_weather(calendar: Calendar) -> list[Violation]:
    """A violation per story rule a day of the calendar breaks; the days are listed by number, never by date text."""
    found: list[Violation] = []
    for n in range(1, DAYS_CHECKED + 1):
        facts, on = calendar.facts(n), calendar.first_day + timedelta(n - 1)
        weather = facts.weather
        if n <= FOG_WEEKS_DAYS and weather != (None if n == FIRST_CLEAR_DAY else "fog"):
            found.append(Violation(WEATHER_STORY, f"day {n} is {weather or 'clear'}, not {'clear' if n == FIRST_CLEAR_DAY else 'fog'}"))
        if weather == "rain" and on.month not in RAIN_MONTHS:
            found.append(Violation(WEATHER_STORY, f"day {n} rains outside spring and autumn"))
        if weather == "snow" and not (on.month == 2 or (on.month == 11 and on.day >= LATE_NOVEMBER_FROM)):
            found.append(Violation(WEATHER_STORY, f"day {n} snows outside February and late November"))
        if weather is None and n > FOG_WEEKS_DAYS and _in_fog_default(on.month, on.day):
            found.append(Violation(WEATHER_STORY, f"day {n} is clear in the fog's default months"))
    return found
