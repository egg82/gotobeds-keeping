"""Season and weather: content data read off the date, the first listed rule that holds, never chance."""
import datetime as dt

import pytest

from gotobeds_app.engine import CalendarFormatError, calendar_from_data
from tests.calendar_contract.build import Data, make

YEAR = [{"from": "01-01", "to": "06-30"}]
SEASONS: list[Data] = [
    {"id": "cold", "when": {"each_year": YEAR}},
    {"id": "warm", "when": {"each_year": [{"from": "07-01", "to": "12-31"}]}},
]


def seasoned(seasons: list[Data] | None = None, weather: list[Data] | None = None) -> Data:
    return {**make("2000-01-01"), "seasons": SEASONS if seasons is None else seasons, "weather": weather or []}


def test_a_day_has_the_season_its_date_falls_in() -> None:
    calendar = calendar_from_data(seasoned())
    assert calendar.facts(1).season == "cold"
    assert calendar.facts(dt.date(2000, 7, 1).toordinal() - dt.date(2000, 1, 1).toordinal() + 1).season == "warm"
    assert calendar.facts(367).season == "cold"


def test_weather_is_the_first_rule_that_holds_and_none_otherwise() -> None:
    weather = [{"id": "snow", "when": {"dates": ["2000-01-03"]}}, {"id": "fog", "when": {"each_year": [{"from": "01-03", "to": "01-04"}]}}]
    calendar = calendar_from_data(seasoned(weather=weather))
    assert [calendar.facts(d).weather for d in (2, 3, 4, 5)] == [None, "snow", "fog", None]


def test_without_seasons_or_weather_a_day_has_neither() -> None:
    facts = calendar_from_data(make("2000-01-01")).facts(1)
    assert (facts.season, facts.weather) == (None, None)


def test_seasons_that_leave_a_day_of_the_year_uncovered_are_refused() -> None:
    with pytest.raises(CalendarFormatError) as e:
        calendar_from_data(seasoned(seasons=SEASONS[:1]))
    assert e.value.where == "seasons"
