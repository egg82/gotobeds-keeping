"""Day facts: what `calendar.facts(day)` reports for a day, and that no year is ever among them."""

import pytest

from gotobeds_app.engine import calendar_from_data
from tests.calendar_contract import oracle
from tests.calendar_contract.build import cal, gen_data

SEEDS = range(40)


def test_facts_follow_the_real_calendar_from_a_known_saturday() -> None:
    """2000-01-01 was a Saturday; 2000 was a leap year, 2001 not."""
    calendar = cal("2000-01-01")
    expected = {
        1: ("saturday", 1, 1), 2: ("sunday", 1, 2), 3: ("monday", 1, 3), 32: ("tuesday", 2, 1),
        60: ("tuesday", 2, 29), 61: ("wednesday", 3, 1), 366: ("sunday", 12, 31), 367: ("monday", 1, 1),
        367 + 58: ("wednesday", 2, 28), 367 + 59: ("thursday", 3, 1),
    }
    for day, (weekday, month, dom) in expected.items():
        f = calendar.facts(day)
        assert (f.day, f.weekday, f.month, f.day_of_month) == (day, weekday, month, dom), day


@pytest.mark.parametrize("seed", SEEDS)
def test_facts_match_the_documented_rules_on_generated_calendars(seed: int) -> None:
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    for day in range(1, 420):
        assert calendar.facts(day) == oracle.facts(data, day), (seed, day)
