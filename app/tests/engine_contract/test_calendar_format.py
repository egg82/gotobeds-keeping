"""The calendar format: unknown and missing fields are refused at every level, with where and why."""
import copy
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.engine import CalendarFormatError, calendar_from_data
from tests.engine_contract.calfix import BASE, data


def refusal(d: Any) -> tuple[str, str]:
    with pytest.raises(CalendarFormatError) as caught:
        calendar_from_data(d)
    return caught.value.where, caught.value.reason


def edit(change: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    d = copy.deepcopy(BASE)
    change(d)
    return d


def test_the_base_calendar_parses() -> None:
    assert calendar_from_data(BASE).facts(1).feast is not None


@pytest.mark.parametrize("key", ["first_day", "feasts", "events", "moon"])
def test_a_missing_top_level_field(key: str) -> None:
    d = data()
    del d[key]
    assert refusal(d) == (key, "missing_field")


def test_unknown_fields_at_every_level() -> None:
    assert refusal(edit(lambda d: d.update(extra=1))) == ("extra", "unknown_field")
    assert refusal(edit(lambda d: d["feasts"][0].update(extra=1))) == ("feasts[0].extra", "unknown_field")
    assert refusal(edit(lambda d: d["events"][1].update(extra=1))) == ("events[1].extra", "unknown_field")
    assert refusal(edit(lambda d: d["events"][1]["when"].update(extra=1))) == ("events[1].when.extra", "unknown_field")
    assert refusal(edit(lambda d: d["moon"]["phases"][0].update(extra=1))) == ("moon.phases[0].extra", "unknown_field")


def test_bad_values_say_where() -> None:
    assert refusal(edit(lambda d: d.update(first_day="2026-13-01"))) == ("first_day", "bad_value")
    assert refusal(edit(lambda d: d["events"][0]["when"].update(weekdays=["funday"]))) == ("events[0].when.weekdays[0]", "bad_value")
    assert refusal(edit(lambda d: d["events"][1].update(hour=24))) == ("events[1].hour", "bad_value")
    assert refusal(edit(lambda d: d["events"][3].update(closes=["dusk"]))) == ("events[3].closes[0]", "bad_value")
    assert refusal(edit(lambda d: d["events"][1].update(closes_in_ending="x"))) == ("events[1].closes_in_ending", "bad_value")
    assert refusal(edit(lambda d: d["events"][3].update(closes_in_ending=3))) == ("events[3].closes_in_ending", "bad_type")
    assert refusal(edit(lambda d: d["events"][3].update(closes_after="lady_day"))) == ("events[3].closes_after", "bad_value")
    assert refusal(edit(lambda d: d["events"][3].update(closes_in_ending="x", closes_after="nowhere"))) == ("events[3].closes_after", "bad_value")
    assert refusal(edit(lambda d: d["feasts"][0]["when"].update(each_year=[{"from": "02-30"}]))) == ("feasts[0].when.each_year[0].from", "bad_value")
    assert refusal(edit(lambda d: d["feasts"][0]["when"].update(each_year=[{"from": "02-29"}]))) == ("feasts[0].when.each_year[0].from", "bad_value")
    assert refusal(edit(lambda d: d["feasts"][0]["when"].update(each_year=[{"from": "03-05", "to": "03-01"}]))) == ("feasts[0].when.each_year[0]", "bad_value")
    assert refusal(edit(lambda d: d["moon"]["phases"][0].update(phase="waxing_crescent"))) == ("moon.phases[0].phase", "bad_value")


def test_bad_types() -> None:
    assert refusal([]) == ("", "bad_type")
    assert refusal(edit(lambda d: d.update(feasts={}))) == ("feasts", "bad_type")
    assert refusal(edit(lambda d: d["events"][0].update(hour="10"))) == ("events[0].hour", "bad_type")
    assert refusal(edit(lambda d: d["events"][0].update(hour=True))) == ("events[0].hour", "bad_type")
    assert refusal(edit(lambda d: d["events"][0].update(id=""))) == ("events[0].id", "bad_type")


def test_a_when_with_no_rule_is_refused() -> None:
    assert refusal(edit(lambda d: d["events"][0].update(when={}))) == ("events[0].when", "bad_value")
    assert refusal(edit(lambda d: d["events"][0].update(when={"weekdays": []}))) == ("events[0].when", "bad_value")


def test_ids_are_unique_across_feasts_and_events() -> None:
    assert refusal(edit(lambda d: d["events"][0].update(id="candlemas"))) == ("events[0].id", "duplicate_id")
    assert refusal(edit(lambda d: d["feasts"][1].update(id="candlemas"))) == ("feasts[1].id", "duplicate_id")


def test_moon_phases_must_ascend_and_follow_the_cycle() -> None:
    swapped = edit(lambda d: d["moon"]["phases"].reverse())
    assert refusal(swapped)[1] == "out_of_order"
    skipped = edit(lambda d: d["moon"]["phases"][1].update(phase="new"))
    assert refusal(skipped) == ("moon.phases[1]", "out_of_order")
    same_day = edit(lambda d: d["moon"]["phases"][1].update(date="2026-02-01"))
    assert refusal(same_day) == ("moon.phases[1]", "out_of_order")


def test_no_events_no_feasts_and_no_phases_is_a_calendar() -> None:
    cal = calendar_from_data({"first_day": "2026-02-02", "feasts": [], "events": [], "moon": {"source": "x", "phases": []}})
    facts = cal.facts(5)
    assert (facts.feast, facts.events, facts.village_names, facts.moon, facts.closed) == (None, (), (), None, ())
