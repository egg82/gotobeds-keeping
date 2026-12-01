"""A gated visit at the counter and on the calendar: it comes only while its `when` holds, and the calendar expects it
only then."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import EndSlot, Next, Serve, World, apply, content_from_data, counter, expected_on, standing

from tests.visits_contract import build as b

DAY_BACK = 7


def gated_world(states: list[str]) -> World:
    """`d_three` (due in 3) on day 1, and `d_alt` on day 7 coming only while `d_three` stands in `states`."""
    data: dict[str, Any] = b.content_data([(1, b.day_of(["d_three"])), (DAY_BACK, b.day_of(["d_alt"]))])
    for visit in data["visits"]:
        if visit["id"] == "d_alt":
            visit["when"] = {"beat": "d_three", "is": states}
    return World(b.calendar(), content_from_data(data), b.cases())


def test_a_gated_visit_comes_while_its_when_holds():
    w = gated_world(["cured_a"])
    served = apply(b.start(w), Serve("d_three", "c1", "r1"), w)
    assert standing(served, "d_three") == "cured_a"
    back = b.to_slot(served, w, DAY_BACK, "morning")
    assert counter(back, w) == "d_alt"
    assert apply(back, Next(), w).ledger[-1].visit == "d_alt"


def test_a_gated_visit_whose_when_does_not_hold_is_passed_over_and_records_nothing():
    w = gated_world(["cured_a"])
    worse = apply(b.start(w), Serve("d_three", "c1", "r2"), w)
    assert standing(worse, "d_three") == "worse_a"
    placed = replace(b.place(w, DAY_BACK, "morning"), results=worse.results)
    assert counter(placed, w) is None
    after = apply(placed, EndSlot(), w)
    assert all(beat != "d_alt" for beat, _ in after.results) and all(o.visit != "d_alt" for o in after.ledger)


def test_a_lapsed_beat_stands_none_and_a_when_on_none_lets_its_visit_come():
    w = gated_world(["none"])
    lapsed = b.to_slot(apply(b.start(w), Next(), w), w, DAY_BACK, "morning")
    assert standing(lapsed, "d_three") == "none"
    assert counter(lapsed, w) == "d_alt"


def test_the_calendar_expects_a_gated_visit_only_while_its_when_holds():
    w = gated_world(["cured_a"])
    start = b.start(w)
    served = apply(start, Serve("d_three", "c1", "r1"), w)
    worse = apply(start, Serve("d_three", "c1", "r2"), w)
    assert expected_on(served, w, DAY_BACK) == ("wilf",)
    assert expected_on(worse, w, DAY_BACK) == ()
    assert expected_on(start, w, DAY_BACK) == ()
    assert expected_on(start, w, 1) == ("wilf",)
