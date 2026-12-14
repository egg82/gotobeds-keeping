"""The spread, the calendar's `water` format, and a `when` on the marsh's hold (`engine/marsh/hold.py`,
`engine/calendar_parse.py`, `engine/content/__init__.py`, `content/when_checks.py`)."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import (CalendarFormatError, ContentFormatError, Hung, When, calendar_from_data, counter, hold_band,
                                 World, scene_from_data, spread)
from tests.marsh_contract.build import calendar, calendar_data, on
from tests.trust_contract.build import afternoon_beats, data, world
from tests.visits_contract.build import place


@pytest.mark.parametrize(("rings", "band"), [(0, "none"), (1, "near"), (2, "near"), (3, "wide"), (5, "wide")])
def test_the_spread_is_the_rings_on_the_wall(rings: int, band: str) -> None:
    state = replace(on(1), wall=tuple(Hung(f"r{i}", 9) for i in range(rings)))
    assert spread(state) == rings and hold_band(state, World(calendar()), "spread") == band


@pytest.mark.parametrize(("water", "where", "reason"), [
    ({"weekly": [1] * 11}, "water.weekly", "bad_value"),
    ({"weekly": [1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1]}, "water.weekly[3]", "bad_value"),
    ({"weekly": [13] + [1] * 11}, "water.weekly[0]", "bad_value"),
    ({"weekly": [True] + [1] * 11}, "water.weekly[0]", "bad_type"),
    ({"read_on": "nobody"}, "water.read_on", "bad_value"),
    ({"start_inches": 0}, "water.start_inches", "bad_value"),
])
def test_the_water_is_refused_where_a_moving_mark_could_stand_still_or_nothing_reads_it(
        water: dict[str, Any], where: str, reason: str) -> None:
    with pytest.raises(CalendarFormatError) as raised:
        calendar(**water)
    assert (raised.value.where, raised.value.reason) == (where, reason)


def test_the_water_is_optional() -> None:
    d = calendar_data()
    del d["water"]
    assert calendar_from_data(d).water is None


def test_a_when_on_the_hold_parses_with_no_beat() -> None:
    scene: dict[str, Any] = {"id": "s", "cast": [], "lines": [], "source": "draft", "when": {"hold": "spread", "is": ["wide"]}}
    assert scene_from_data(scene).when == When(None, ("wide",), hold="spread")
    scene["when"] = {"hold": "spread", "trust": "pat", "is": ["wide"]}
    with pytest.raises(ContentFormatError) as raised:
        scene_from_data(scene)
    assert (raised.value.where, raised.value.reason) == ("when", "conflicting_fields")


def _gated(when: dict[str, Any], where: str = "scenes") -> dict[str, Any]:
    d = data()
    if where == "scenes":
        d["scenes"][0]["when"] = when
    else:
        d["visits"][0]["when"] = when
    return d


def test_a_scene_waiting_on_the_spread_comes_only_while_it_stands_in_that_band() -> None:
    d = _gated({"hold": "spread", "is": ["near"]})
    w = world(d)
    assert afternoon_beats(w, 0) == []
    state = replace(place(w, 1, "afternoon"), wall=(Hung("r", 9),))
    assert counter(state, w) == "s_close"


@pytest.mark.parametrize(("when", "where", "found"), [
    ({"hold": "spread", "is": ["none", "near", "wide"]}, "scenes", []),
    ({"hold": "stuck", "is": ["moving", "four"]}, "scenes", []),
    ({"hold": "saltcote", "is": ["forty", "forty_one", "none"]}, "scenes", []),
    ({"hold": "saltcote", "is": ["forty_two"]}, "scenes", [("scenes[0].when.is[0]", "unknown_state")]),
    ({"hold": "tide", "is": ["near"]}, "scenes", [("scenes[0].when.hold", "unknown_id")]),
    ({"hold": "spread", "is": ["four"]}, "scenes", [("scenes[0].when.is[0]", "unknown_state")]),
    ({"hold": "stuck", "is": ["two"]}, "visits", [("visits[0].when.is[0]", "unsettled_state")]),
])
def test_the_checks_refuse_an_unknown_reading_or_band_and_a_visit_waiting_on_one(
        when: dict[str, Any], where: str, found: list[tuple[str, str]]) -> None:
    problems = [(p.where, p.reason) for p in check_whens(world(_gated(when, where)).content, {})]
    assert problems == found


def test_a_ring_with_no_due_day_hangs_on_the_wall_and_counts_toward_the_spread() -> None:
    state = replace(on(1), wall=(Hung("called", None), Hung("kept", 9), Hung("kept2", 9)))
    assert spread(state) == 3 and hold_band(state, World(calendar()), "spread") == "wide"
