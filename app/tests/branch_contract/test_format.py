"""The branching format: a visit's `when`, and a played day placed `after` an earlier one."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, When
from tests.content_contract.build import content, data, put

GATED = {"beat": "ann_visit", "is": ["o_tea"]}


def refusal(d: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as e:
        content(d)
    return e.value.where, e.value.reason


def test_a_diagnosis_visit_carries_a_when():
    visit = content(put(data(), ("visits", 0, "when"), GATED)).visits[0]
    assert visit.when == When("ann_visit", ("o_tea",))
    assert content(data()).visits[0].when is None


def test_a_trade_visit_carries_a_when():
    visit = content(put(data(), ("visits", 1, "when"), GATED)).visits[1]
    assert visit.kind == "trade" and visit.when == When("ann_visit", ("o_tea",))


@pytest.mark.parametrize("value,where,reason", [
    ({"beat": "ann_visit", "is": []}, "visits[0].when.is", "bad_value"),
    ({"beat": "ann_visit"}, "visits[0].when.is", "missing_field"),
    ({"beat": "", "is": ["o_tea"]}, "visits[0].when.beat", "bad_type"),
    ({"beat": "ann_visit", "is": ["o_tea"], "or": 1}, "visits[0].when.or", "unknown_field"),
])
def test_a_malformed_visit_when_is_refused_at_its_path(value: Any, where: str, reason: str):
    assert refusal(put(data(), ("visits", 0, "when"), value)) == (where, reason)


def _later(d: dict[str, Any], placement: dict[str, Any]) -> dict[str, Any]:
    """`d` with the scene moved from unplaced onto a second played day placed by `placement`."""
    d["days"]["unplaced"] = []
    d["days"]["played"].append({**placement, "morning": ["dusk"], "afternoon": [], "night": [], "source": "draft"})
    return d


def test_a_played_day_after_a_beat_falls_that_many_days_after_the_day_placing_it():
    days = content(_later(data(), {"after": {"beat": "bo_visit", "days": 9}})).days.played
    assert [d.day for d in days] == [1, 10]


def test_after_chains_through_a_day_that_was_itself_placed_after():
    d = _later(data(), {"after": {"beat": "ann_visit", "days": 4}})
    d["days"]["played"].append({"after": {"beat": "dusk", "days": 3}, "morning": [], "afternoon": [], "night": [],
                                "source": "draft"})
    assert [x.day for x in content(d).days.played] == [1, 5, 8]


@pytest.mark.parametrize("placement,where,reason", [
    ({"day": 3, "after": {"beat": "bo_visit", "days": 2}}, "days.played[1]", "conflicting_fields"),
    ({}, "days.played[1].day", "missing_field"),
    ({"after": {"beat": "dusk", "days": 2}}, "days.played[1].after.beat", "bad_value"),
    ({"after": {"beat": "nobody", "days": 2}}, "days.played[1].after.beat", "bad_value"),
    ({"after": {"beat": "bo_visit", "days": 0}}, "days.played[1].after.days", "bad_value"),
    ({"after": {"beat": "bo_visit"}}, "days.played[1].after.days", "missing_field"),
    ({"after": {"beat": "bo_visit", "days": 1, "x": 1}}, "days.played[1].after.x", "unknown_field"),
])
def test_a_bad_after_is_refused_at_its_path(placement: dict[str, Any], where: str, reason: str):
    assert refusal(_later(data(), placement)) == (where, reason)


def test_a_resolved_day_out_of_order_is_refused():
    d = _later(data(), {"day": 5})
    d["days"]["played"].append({"after": {"beat": "ann_visit", "days": 2}, "morning": [], "afternoon": [], "night": [],
                                "source": "draft"})
    assert refusal(d) == ("days.played[2].day", "bad_value")
