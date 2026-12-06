"""A `when` on `said` (`counter/said.py`): it parses with or without `is`, holds once the line is in `State.said`, and names a
line that exists and that a candidate with a `when` can write (its place among the kinds is pinned in `test_when_fields.py`)."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import ContentFormatError, When, World, holds, scene_from_data
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from tests.content_contract.build import content, data, entry, put
from tests.marsh_contract.build import calendar, on



def test_said_parses_with_or_without_is_and_holds_once_the_line_is_written() -> None:
    assert when_from_data({"said": "l"}, "w") == when_from_data({"said": "l", "is": ["said"]}, "w") == When(None, ("said",), said="l")
    w, when = World(calendar()), When(None, ("said",), said="l")
    assert not holds(on(3), w, when)
    assert holds(replace(on(3), said=(("v", "l", 3),)), w, when)
    assert holds(on(3), w, When(None, ("unsaid",), said="l"))


def test_said_is_refused_beside_another_condition_and_when_an_is_is_missing_elsewhere() -> None:
    for bad, where, reason in [({"said": "l", "hold": "stuck"}, "w", "conflicting_fields"), ({"hold": "stuck"}, "w.is", "missing_field")]:
        with pytest.raises(ContentFormatError) as raised:
            scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft", "when": bad})
        assert (raised.value.where, raised.value.reason) == (f"when{where[1:]}", reason)


def _with_said(line: str, news_when: Any) -> list[tuple[str, str, tuple[str, ...]]]:
    d = data()
    visit = entry(d, "visits", "ann_visit")
    put(visit, ("news",), [{"line": "ann_tonic", "when": news_when}, {"line": "ann_cordial"}])
    d["scenes"][0]["when"] = {"said": line, "is": ["said"]}
    return [(p.where, p.reason, p.detail) for p in check_whens(content(d), {})]


def test_a_said_that_names_a_line_that_cannot_be_written_is_a_problem_and_a_real_one_is_not() -> None:
    plain = {"hold": "stuck", "is": ["moving"]}
    assert _with_said("ann_tonic", plain) == []
    assert _with_said("no_such_line", plain) == [("scenes[0].when.said", "unknown_id", ())]
    assert _with_said("ann_cordial", plain) == [("scenes[0].when.said", "never_said", ())], "the fallback is never written"
    assert _with_said("ann_plain", plain) == [("scenes[0].when.said", "never_said", ())], "a line no candidate carries"


def test_the_record_names_the_day_each_line_was_shown_and_what_a_day_showed() -> None:
    from gotobeds_app.engine.counter.said import note_said, said_on

    state = note_said(note_said(replace(on(3)), "a", "line_a"), "b", "line_b")
    later = note_said(replace(state, day=4), "c", "line_c")
    assert state.said == (("a", "line_a", 3), ("b", "line_b", 3))
    assert said_on(later, 3) == ("line_a", "line_b") and said_on(later, 4) == ("line_c",) and said_on(later, 5) == ()
    assert note_said(later, "a", "other") == later, "a place that has one written writes no second"
