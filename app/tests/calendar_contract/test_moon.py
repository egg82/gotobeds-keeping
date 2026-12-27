"""The moon: principal phases on their listed dates, the phase between two of them, and unknown outside the data."""
import datetime as dt


from gotobeds_app.engine import Moon, calendar_from_data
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


def test_the_generated_tables_exercise_every_phase_and_the_unknown() -> None:
    seen: set[Moon | None] = set()
    for seed in range(40):
        calendar = calendar_from_data(gen_data(seed))
        seen |= {calendar.facts(d).moon for d in range(1, 420)}
    assert seen == {None, *Moon}
