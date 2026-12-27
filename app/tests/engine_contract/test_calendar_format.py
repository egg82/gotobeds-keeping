"""The calendar format: the refusals `tests/calendar_contract/test_format.py`, which holds the rest, has no case of."""
import copy
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.engine import CalendarFormatError, calendar_from_data
from tests.engine_contract.calfix import BASE


def refusal(d: Any) -> tuple[str, str]:
    with pytest.raises(CalendarFormatError) as caught:
        calendar_from_data(d)
    return caught.value.where, caught.value.reason


def edit(change: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    d = copy.deepcopy(BASE)
    change(d)
    return d


def test_a_closure_keyed_to_an_ending_names_a_closing_event_and_a_known_feast() -> None:
    assert refusal(edit(lambda d: d["events"][1].update(closes_in_ending="x"))) == ("events[1].closes_in_ending", "bad_value")
    assert refusal(edit(lambda d: d["events"][3].update(closes_in_ending=3))) == ("events[3].closes_in_ending", "bad_type")
    assert refusal(edit(lambda d: d["events"][3].update(closes_after="lady_day"))) == ("events[3].closes_after", "bad_value")
    assert refusal(edit(lambda d: d["events"][3].update(closes_in_ending="x", closes_after="nowhere"))) == ("events[3].closes_after", "bad_value")


def test_true_is_not_an_hour() -> None:
    assert refusal(edit(lambda d: d["events"][0].update(hour=True))) == ("events[0].hour", "bad_type")


def test_two_moon_phases_on_one_date_are_refused() -> None:
    same_day = edit(lambda d: d["moon"]["phases"][1].update(date="2026-02-01"))
    assert refusal(same_day) == ("moon.phases[1]", "out_of_order")
