"""A `when` on `said` (`counter/news.py`): it parses with or without `is`, holds once the line is in `State.said`, names a
line that exists and that a candidate with a `when` can write, and every `When` field survives `conditions` and
`when_from_data`."""
from dataclasses import fields, replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import ContentFormatError, When, World, holds, scene_from_data
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from tests.content_contract.build import content, data, entry, put
from tests.marsh_contract.build import calendar, on

ONE_OF_EACH: dict[str, Any] = {
    "beat": {"beat": "b", "is": ["seen"]}, "trust": {"trust": "pat", "is": ["even"]}, "hold": {"hold": "stuck", "is": ["one"]},
    "asked": {"asked": "pat", "is": ["never"]}, "terms": {"terms": "pat", "is": ["gave"]}, "ending": {"ending": "e", "is": ["light"]},
    "door": {"door": "e", "is": ["pat"]}, "fiction": {"fiction": "f", "is": ["light"]}, "way": {"way": "pat", "is": ["begun"]},
    "ring": {"ring": "r", "is": ["hung"]}, "heavier": {"heavier": ["years", "sleep"], "is": ["years"]},
    "fate": {"fate": "pat", "is": ["kept"]}, "returned": {"returned": "today", "is": ["shown"]}, "said": {"said": "l", "is": ["said"]},
}


@pytest.mark.parametrize("kind", ONE_OF_EACH)
def test_every_kind_of_condition_survives_the_list_form_and_conditions(kind: str) -> None:
    alone = when_from_data(ONE_OF_EACH[kind], "w")
    listed = when_from_data([{"beat": "x", "is": ["seen"]}, ONE_OF_EACH[kind]], "w")
    assert listed.also == (alone,) and listed.conditions[1] == alone
    again = when_from_data([ONE_OF_EACH[kind], {"beat": "x", "is": ["seen"]}], "w")
    assert again.conditions[0] == alone, "the first condition keeps its own field through the list form"


def test_a_when_field_has_a_kind_that_fills_it() -> None:
    kinds = {f.name for f in fields(When)} - {"states", "also"}
    assert kinds == set(ONE_OF_EACH), "a field added to When needs its kind in ONE_OF_EACH and in the parser's _ON"


def test_said_parses_with_or_without_is_and_holds_once_the_line_is_written() -> None:
    assert when_from_data({"said": "l"}, "w") == when_from_data({"said": "l", "is": ["said"]}, "w") == When(None, ("said",), said="l")
    w, when = World(calendar()), When(None, ("said",), said="l")
    assert not holds(on(3), w, when)
    assert holds(replace(on(3), said=(("v", "l"),)), w, when)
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
