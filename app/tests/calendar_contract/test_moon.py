"""The moon: principal phases on their listed dates, the phase between two of them, and unknown outside the data."""
import datetime as dt

import pytest

from gotobeds_app.engine import Moon, calendar_from_data
from tests.calendar_contract import oracle
from tests.calendar_contract.build import Data, cal, gen_data, iso

FIRST = dt.date(2031, 2, 26)
CYCLE: list[Data] = [
    {"date": "2031-03-01", "phase": "new"},
    {"date": "2031-03-08", "phase": "first_quarter"},
    {"date": "2031-03-16", "phase": "full"},
    {"date": "2031-03-23", "phase": "last_quarter"},
    {"date": "2031-03-30", "phase": "new"},
]


def moon_by_date(phases: list[Data], first: dt.date, days: int = 60) -> dict[str, Moon | None]:
    calendar = cal(iso(first), phases=phases)
    return {iso(calendar.date_of(d)): calendar.facts(d).moon for d in range(1, days + 1)}


def span(moons: dict[str, Moon | None], start: str, end: str) -> list[Moon | None]:
    return [m for d, m in moons.items() if start <= d <= end]


def test_the_principal_phases_fall_on_their_dates() -> None:
    moons = moon_by_date(CYCLE, FIRST)
    assert [moons[p["date"]] for p in CYCLE] == [Moon.NEW, Moon.FIRST_QUARTER, Moon.FULL, Moon.LAST_QUARTER, Moon.NEW]


def test_the_dates_between_two_phases_are_the_one_after_the_earlier() -> None:
    moons = moon_by_date(CYCLE, FIRST)
    assert span(moons, "2031-03-02", "2031-03-07") == [Moon.WAXING_CRESCENT] * 6
    assert span(moons, "2031-03-09", "2031-03-15") == [Moon.WAXING_GIBBOUS] * 7
    assert span(moons, "2031-03-17", "2031-03-22") == [Moon.WANING_GIBBOUS] * 6
    assert span(moons, "2031-03-24", "2031-03-29") == [Moon.WANING_CRESCENT] * 6


def test_the_moon_is_unknown_before_the_first_date_and_after_the_last() -> None:
    moons = moon_by_date(CYCLE, FIRST)
    assert span(moons, "2031-02-26", "2031-02-28") == [None] * 3
    assert span(moons, "2031-03-31", "2031-04-26") == [None] * 27
    assert moons["2031-03-30"] is Moon.NEW


def test_the_moon_is_never_extrapolated_a_long_way_out() -> None:
    calendar = cal(iso(FIRST), phases=CYCLE)
    assert [calendar.facts(d).moon for d in (40, 100, 500, 5000)] == [None] * 4


def test_with_no_phases_the_moon_is_always_unknown() -> None:
    calendar = cal("2031-03-01")
    assert {calendar.facts(d).moon for d in range(1, 400)} == {None}


def test_one_listed_phase_is_known_on_its_own_date_only() -> None:
    moons = moon_by_date([{"date": "2031-03-10", "phase": "full"}], dt.date(2031, 3, 5), 12)
    assert {d: m for d, m in moons.items() if m is not None} == {"2031-03-10": Moon.FULL}


def test_phases_listed_the_day_after_each_other_leave_no_between_dates() -> None:
    phases: list[Data] = [{"date": f"2031-03-{10 + i}", "phase": p}
                          for i, p in enumerate(["new", "first_quarter", "full", "last_quarter", "new"])]
    moons = moon_by_date(phases, dt.date(2031, 3, 10), 5)
    assert list(moons.values()) == [Moon.NEW, Moon.FIRST_QUARTER, Moon.FULL, Moon.LAST_QUARTER, Moon.NEW]


@pytest.mark.parametrize(("phase", "after"), [
    ("new", Moon.WAXING_CRESCENT), ("first_quarter", Moon.WAXING_GIBBOUS),
    ("full", Moon.WANING_GIBBOUS), ("last_quarter", Moon.WANING_CRESCENT),
])
def test_a_long_gap_after_a_phase_is_that_phases_follower_all_the_way(phase: str, after: Moon) -> None:
    following = {"new": "first_quarter", "first_quarter": "full", "full": "last_quarter", "last_quarter": "new"}[phase]
    phases: list[Data] = [{"date": "2031-03-10", "phase": phase}, {"date": "2031-06-10", "phase": following}]
    moons = moon_by_date(phases, dt.date(2031, 3, 10), 100)
    assert set(span(moons, "2031-03-11", "2031-06-09")) == {after}
    assert moons["2031-03-10"] is Moon(phase) and moons["2031-06-10"] is Moon(following)


def test_phases_dated_before_day_one_still_give_day_one_its_moon() -> None:
    phases: list[Data] = [{"date": "2031-02-20", "phase": "new"}, {"date": "2031-02-27", "phase": "first_quarter"},
                          {"date": "2031-03-06", "phase": "full"}]
    calendar = cal("2031-03-01", phases=phases)
    assert calendar.facts(1).moon is Moon.WAXING_GIBBOUS
    assert calendar.facts(6).moon is Moon.FULL
    assert calendar.facts(7).moon is None


def test_the_moon_is_laid_on_real_dates_so_the_year_matters_to_the_moon_table() -> None:
    phases: list[Data] = [{"date": "2031-03-10", "phase": "new"}, {"date": "2031-03-18", "phase": "first_quarter"}]
    same_day_other_year = cal("2032-03-10", phases=phases)
    assert same_day_other_year.facts(1).moon is None


@pytest.mark.parametrize("seed", range(40))
def test_the_moon_matches_the_documented_rule_on_generated_tables(seed: int) -> None:
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    for day in range(1, 500):
        assert calendar.facts(day).moon == oracle.moon_on(data, calendar.date_of(day)), (seed, day)


def test_the_generated_tables_exercise_every_phase_and_the_unknown() -> None:
    seen: set[Moon | None] = set()
    for seed in range(40):
        calendar = calendar_from_data(gen_data(seed))
        seen |= {calendar.facts(d).moon for d in range(1, 500)}
    assert seen == {None, *Moon}
