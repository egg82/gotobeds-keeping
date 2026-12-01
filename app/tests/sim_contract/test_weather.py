"""The story's weather rules hold over the shipped calendar, and each check goes red on a planted violation."""

from dataclasses import replace
from datetime import date

from gotobeds_app.engine import Calendar
from gotobeds_app.engine.calendar import Spell
from gotobeds_app.engine.when import When
from gotobeds_app.sim.content.weather import check_weather
from tests.sim_contract.lib import library


def _planted(id: str, on: str) -> Calendar:
    """The shipped calendar with `id` put first on one date, so it wins that day."""
    calendar = library().calendar
    spell = Spell(id, When(dates=frozenset({date.fromisoformat(on)})))
    return replace(calendar, weather=(spell, *calendar.weather))


def test_the_shipped_calendar_keeps_the_story_weather():
    assert check_weather(library().calendar) == []


def test_a_day_in_the_first_two_weeks_that_is_not_the_story_weather_goes_red():
    assert check_weather(_planted("snow", "2026-02-05"))  # day 4 is not fog
    assert check_weather(_planted("fog", "2026-02-08"))  # day 7 is not clear
    assert check_weather(_planted("rain", "2026-02-12"))


def test_rain_and_snow_out_of_season_go_red():
    assert check_weather(_planted("rain", "2026-07-20"))
    assert check_weather(_planted("snow", "2026-11-10"))
    assert check_weather(_planted("snow", "2026-06-02"))
    assert check_weather(_planted("rain", "2026-11-12")) == [], "autumn rain is the control and stays quiet"


def test_a_calendar_with_no_weather_breaks_the_fog_default_and_the_first_weeks():
    details = [v.detail for v in check_weather(replace(library().calendar, weather=()))]
    assert any("fog's default" in d for d in details)
    assert sum("not fog" in d for d in details) == 13
