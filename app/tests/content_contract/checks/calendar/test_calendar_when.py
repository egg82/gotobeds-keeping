"""A `when` on the calendar: `season`, `weather` and `calendar` with `within` hold by the day's calendar facts, parse with
their windows, and are checked against the calendar's own ids; a visit's own `when` may not wait on them."""
from typing import Any

import pytest

from gotobeds_app.content.news.calendar_when import check_calendar_whens
from gotobeds_app.engine import ContentFormatError, World, holds, scene_from_data
from gotobeds_app.engine.calendar_parse import calendar_from_data
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from tests.content_contract.build import content, data, entry, put
from tests.marsh_contract.build import calendar_data, on

CAL = calendar_from_data({
    **calendar_data(),
    "seasons": [{"id": "cold", "when": {"each_year": [{"from": "01-01", "to": "03-31"}]}},
                {"id": "warm", "when": {"each_year": [{"from": "04-01", "to": "12-31"}]}}],
    "weather": [{"id": "snow", "when": {"each_year": [{"from": "02-18", "to": "02-21"}]}}],
})
WORLD = World(CAL)
FAIR = 89
"""The fair's day: 1 May, `calendar_data`'s `fair` event, 88 days after day 1 (2 February)."""


def _in(when: dict[str, Any], day: int) -> bool:
    return holds(on(day), WORLD, when_from_data(when, "w"))


def test_season_and_weather_read_the_days_calendar_facts() -> None:
    assert _in({"season": "today", "is": ["cold"]}, 10) and not _in({"season": "today", "is": ["warm"]}, 10)
    assert _in({"season": "today", "is": ["warm"]}, FAIR)
    assert _in({"weather": "today", "is": ["snow"]}, 17) and _in({"weather": "today", "is": ["none"]}, 16)
    assert not _in({"weather": "today", "is": ["snow"]}, 22)


def test_a_calendar_window_counts_days_from_the_start_and_negative_is_before() -> None:
    after = {"calendar": "fair", "within": [1, 14]}
    assert [_in(after, d) for d in (FAIR - 1, FAIR, FAIR + 1, FAIR + 14, FAIR + 15)] == [False, False, True, True, False]
    before = {"calendar": "fair", "within": [-3, 0]}
    assert [_in(before, d) for d in (FAIR - 4, FAIR - 3, FAIR, FAIR + 1)] == [False, True, True, False]
    assert _in({**after, "is": ["out"]}, FAIR) and not _in({"calendar": "fair", "within": [0, 0], "is": ["out"]}, FAIR)
    assert _in({"calendar": "fair", "within": [0, 0]}, FAIR), "`is` defaults to in"


@pytest.mark.parametrize("bad, where, reason", [
    ({"calendar": "fair", "is": ["in"]}, "w.within", "missing_field"),
    ({"season": "today", "is": ["cold"], "within": [0, 1]}, "w.within", "conflicting_fields"),
    ({"calendar": "fair", "within": [0, 1, 2]}, "w.within", "bad_value"),
    ({"calendar": "fair", "within": [5, 1]}, "w.within", "bad_value"),
    ({"calendar": "fair", "within": [0, 4000]}, "w.within[1]", "bad_value"),
    ({"season": "today"}, "w.is", "missing_field"),
])
def test_a_malformed_calendar_condition_is_refused(bad: dict[str, Any], where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as raised:
        scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft", "when": bad})
    assert (raised.value.where, raised.value.reason) == (f"when{where[1:]}", reason)


def _problems(when: Any, on_visit: bool = False) -> list[tuple[str, str]]:
    d = data()
    if on_visit:
        entry(d, "visits", "ann_visit")["when"] = when
    else:
        put(entry(d, "visits", "ann_visit"), ("news",), [{"line": "ann_tonic", "when": when}, {"line": "ann_cordial"}])
    return [(p.where, p.reason) for p in check_calendar_whens(content(d), CAL)]


def test_the_check_finds_a_planted_unknown_id_state_or_visit_wait_and_passes_a_good_one() -> None:
    assert _problems({"season": "today", "is": ["cold", "warm"]}) == []
    assert _problems({"weather": "today", "is": ["snow", "none"]}) == []
    assert _problems({"calendar": "fair", "within": [0, 14]}) == []
    assert _problems({"season": "today", "is": ["thaw"]}) == [("visits[0].news[0].when.is[0]", "unknown_state")]
    assert _problems({"weather": "today", "is": ["hail"]}) == [("visits[0].news[0].when.is[0]", "unknown_state")]
    assert _problems({"calendar": "nowhere", "within": [0, 1]}) == [("visits[0].news[0].when.calendar", "unknown_id")]
    assert _problems({"calendar": "fair", "within": [0, 1], "is": ["maybe"]}) == [("visits[0].news[0].when.is[0]", "unknown_state")]
    assert _problems({"season": "today", "is": ["cold"]}, on_visit=True) == [("visits[0].when.is[0]", "unsettled_state")]
    assert _problems({"season": "other", "is": ["cold"]}) == [("visits[0].news[0].when.season", "bad_value")]
