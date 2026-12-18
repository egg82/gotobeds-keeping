"""The shipped calendar data (gotobeds_app/content/calendar.json): it loads, and its dates land where the story says."""
import json
from pathlib import Path
from datetime import date, timedelta

import pytest

from gotobeds_app import engine
from gotobeds_app.content import load_calendar
from gotobeds_app.content.calendar import PATH

CAL = load_calendar()


def day_of(month: int, day: int, year: int = 2026) -> int:
    return (date(year, month, day) - CAL.first_day).days + 1


def feast_on(day: int) -> str | None:
    feast = CAL.facts(day).feast
    return None if feast is None else feast.id


def test_day_one_is_candlemas_on_a_monday() -> None:
    f = CAL.facts(1)
    assert (f.month, f.day_of_month, f.weekday) == (2, 2, "monday")
    assert f.feast is not None and f.feast.id == "candlemas"


@pytest.mark.parametrize("feast,month,day", [("lady_day", 3, 25), ("may_day", 5, 1), ("lammas", 8, 1),
                                             ("michaelmas", 9, 29), ("martinmas", 11, 11), ("christmas", 12, 25),
                                             ("midsummer_eve", 6, 23), ("bonfire_night", 11, 5)])
def test_the_feasts_fall_on_their_dates_each_year(feast: str, month: int, day: int) -> None:
    for year in (2026, 2027):
        found = CAL.facts(day_of(month, day, year)).feast
        assert found is not None and found.id == feast


def test_plough_monday_is_the_first_monday_after_epiphany() -> None:
    for year in (2027, 2028):
        first = next(d for d in (date(year, 1, 7) + timedelta(n) for n in range(7)) if d.weekday() == 0)
        found = CAL.facts(day_of(first.month, first.day, year)).feast
        assert found is not None and found.id == "plough_monday"


def test_easter_is_a_sunday_and_shrove_tuesday_forty_seven_days_before_it() -> None:
    for year in (2026, 2027, 2028):
        easter = next(d for d in range(1, 1100) if feast_on(d) == "easter" and CAL.date_of(d).year == year)
        assert CAL.facts(easter).weekday == "sunday" and CAL.facts(easter - 47).weekday == "tuesday"
        assert feast_on(easter - 47) == "shrove_tuesday"


def test_the_story_years_four_fixed_feasts_fall_on_the_almanacs_days() -> None:
    """The almanac's fixed points: days 16, 63, 142 and 277."""
    assert [(d, feast_on(d)) for d in (16, 63, 142, 277)] == [
        (16, "shrove_tuesday"), (63, "easter"), (142, "midsummer_eve"), (277, "bonfire_night")]


def test_the_weekly_events_and_village_names() -> None:
    week = {f.weekday: f for f in (CAL.facts(d) for d in range(1, 8))}
    assert {d for d, f in week.items() if "carter" in {e.id for e in f.events}} == {"tuesday", "friday"}
    assert week["thursday"].village_names == ("Mr Cobb",)
    assert [e.hour for e in week["thursday"].events] == [10]
    assert week["saturday"].village_names == ("Chalk",)
    assert week["monday"].village_names == week["wednesday"].village_names == ()


def test_the_nine_nights_are_open_nights_until_the_ending_closes_them() -> None:
    assert not [d for d in range(1, 800) if CAL.facts(d).closed]
    ending = "nine_nights"
    closed = [d for d in range(1, 800) if CAL.facts(d, ending).closed]
    assert not [d for d in closed if CAL.date_of(d).year == 2026]   # the ending plays after the first Martinmas
    nights = [d for d in closed if CAL.date_of(d).year == 2027 and CAL.date_of(d).month == 3]
    assert nights == list(range(day_of(3, 16, 2027), day_of(3, 25, 2027)))   # 16 to 24 March, before Lady Day
    assert all(CAL.facts(d, ending).closed == (engine.Slot.NIGHT,) for d in closed)
    assert not [d for d in range(1, 800) if CAL.facts(d, "another_ending").closed]


def test_the_may_fair_is_on_may_day() -> None:
    assert "may_fair" in {e.id for e in CAL.facts(day_of(5, 1)).events}


def test_the_moon_is_known_for_the_first_two_years_and_unknown_past_the_data() -> None:
    assert all(CAL.facts(d).moon is not None for d in range(1, 731))
    assert CAL.facts(day_of(2, 1, 2026) + 1).moon == engine.Moon.WANING_GIBBOUS   # the day after the 1 February full moon
    assert CAL.facts(day_of(1, 1, 2030)).moon is None


def test_the_moon_source_is_recorded_and_the_april_count_is_left_out() -> None:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    assert "astropixels.com" in data["moon"]["source"]
    assert "april_count" not in {e["id"] for e in data["events"]}


def test_a_malformed_file_raises_a_format_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"first_day": "2026-02-02"}', encoding="utf-8")
    with pytest.raises(engine.CalendarFormatError):
        load_calendar(bad)


def test_the_four_seasons_turn_in_order_and_the_first_day_is_winter() -> None:
    days = [1, day_of(2, 14), day_of(2, 15), day_of(4, 14), day_of(4, 15), day_of(7, 31), day_of(8, 1), day_of(11, 30), day_of(12, 1)]
    assert [CAL.facts(d).season for d in days] == ["winter", "winter", "thaw", "thaw", "green", "green", "harvest", "harvest", "winter"]


def test_every_weather_the_data_lists_falls_on_some_day_of_the_year() -> None:
    seen = {CAL.facts(d).weather for d in range(1, 366)}
    assert {"snow", "fog", "rain", None} <= seen
