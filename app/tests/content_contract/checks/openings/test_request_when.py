"""A request line may carry a `when`, as an opening line does (`engine/content/parse_visits.py`): the line is said only
while it holds, never on the ask or the signs, and every path through the request keeps the same clue spans
(`content/openings/requests.py`)."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.content.openings.checks import check_openings
from gotobeds_app.content.openings.requests import check_requests
from gotobeds_app.engine import ContentFormatError, World
from gotobeds_app.engine.counter.news import request_lines
from tests.content_contract.build import calendar, content, data, entry, line, span
from tests.marsh_contract.build import on

TRADED = {"beat": "bo_visit", "is": ["traded"]}
NOT_TRADED = {"beat": "bo_visit", "is": ["unmet", "left"]}
LAPSED = {"ring": "rg", "is": ["lapsed"]}
NOT_LAPSED = {"ring": "rg", "is": ["unhung", "hung", "let_go", "released"]}


def _split(when: Any = TRADED, other: Any = NOT_TRADED, other_points: bool = True) -> dict[str, Any]:
    """The ann visit with a fourth request line in two siblings: `ann_pale_now` while `when` holds, `ann_pale_still` while
    `other` does; the first always points at f_pale, the second only when `other_points`."""
    d = data()
    d["lines"] += [line("ann_pale_now", "ann", spans=[span("She's gone pale now", ("feature", "f_pale"))]),
                   line("ann_pale_still", "ann", spans=[span("She's still pale", *([("feature", "f_pale")] if other_points else []))])]
    entry(d, "visits", "ann_visit")["request"] = ["ann_ask", "ann_plain", {"line": "ann_pale_now", "when": when},
                                                 {"line": "ann_pale_still", "when": other}]
    return d


def _unpaired(d: dict[str, Any]) -> list[str]:
    return [p.where for p in check_requests(content(d), {}, {}, {})]


def test_a_request_entry_with_a_when_parses_beside_plain_ones() -> None:
    visit = next(v for v in content(_split()).visits if v.id == "ann_visit")
    assert visit.request == ("ann_ask", "ann_plain", "ann_pale_now", "ann_pale_still")
    assert [w is not None for w in visit.request_when] == [False, False, True, True]


def test_the_lines_a_request_says_follow_its_whens() -> None:
    c = content(_split())
    visit = next(v for v in c.visits if v.id == "ann_visit")
    world = World(calendar(), c)
    traded = replace(on(3), results=(("bo_visit", "traded"),))
    assert request_lines(on(3), world, visit) == ("ann_ask", "ann_plain", "ann_pale_still")
    assert request_lines(traded, world, visit) == ("ann_ask", "ann_plain", "ann_pale_now")


@pytest.mark.parametrize("j", [0, 1])
def test_the_ask_and_the_signs_carry_no_when(j: int) -> None:
    d = data()
    request = entry(d, "visits", "ann_visit")["request"]
    request[j] = {"line": request[j], "when": TRADED}
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == (f"visits[0].request[{j}].when", "bad_value")


def test_siblings_covering_every_state_with_the_same_clues_pass() -> None:
    assert _unpaired(_split()) == []


@pytest.mark.parametrize(("d", "where"), [
    (_split(other_points=False), ["visits[0].request[2].when", "visits[0].request[3].when"]),
    (_split(other={"beat": "bo_visit", "is": ["unmet"]}), ["visits[0].request[2].when", "visits[0].request[3].when"]),
    (_split(when=[TRADED, {"slept": "today", "is": ["slept"]}]), ["visits[0].request[2].when", "visits[0].request[3].when"]),
    (_split(other={"beat": "dusk", "is": ["unmet"]}), ["visits[0].request[2].when", "visits[0].request[3].when"]),
], ids=["a_path_loses_the_clue", "a_state_is_left_out", "a_when_with_also", "the_sibling_reads_another_beat"])
def test_a_request_when_with_no_complement_carrying_its_clues_is_unpaired(d: dict[str, Any], where: list[str]) -> None:
    assert _unpaired(d) == where


def test_a_lone_request_when_is_unpaired() -> None:
    d = _split()
    entry(d, "visits", "ann_visit")["request"][3] = "ann_pale_still"
    assert _unpaired(d) == ["visits[0].request[2].when"]


def test_a_request_when_is_checked_as_a_scenes_is() -> None:
    found = [(p.where, p.reason) for p in check_whens(content(_split(when={"beat": "bo_visit", "is": ["no_such_state"]})), {})]
    assert found == [("visits[0].request[2].when.is[0]", "unknown_state")]
    assert [(p.where, p.reason) for p in check_openings(content(_split(when={"beat": "no_such_beat", "is": ["unmet"]})))] == [
        ("visits[0].request[2].when.beat", "unknown_id")]


def _ringed(**kw: Any) -> dict[str, Any]:
    d = _split(**kw)
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29", "holders": ["ann"], "source": "draft"}]
    return d


@pytest.mark.parametrize(("d", "where"), [
    (_ringed(when=LAPSED, other=NOT_LAPSED), []),
    (_ringed(when=LAPSED, other=NOT_LAPSED, other_points=False), ["visits[0].request[2].when", "visits[0].request[3].when"]),
    (_ringed(when=LAPSED, other={"ring": "rg", "is": ["hung"]}), ["visits[0].request[2].when", "visits[0].request[3].when"]),
    (_ringed(when=LAPSED, other=NOT_TRADED), ["visits[0].request[2].when", "visits[0].request[3].when"]),
], ids=["a_ring_pair", "a_ring_path_loses_the_clue", "a_ring_state_is_left_out", "a_beat_is_not_the_ring"])
def test_a_request_when_on_a_ring_is_paired_over_the_ring_states(d: dict[str, Any], where: list[str]) -> None:
    assert _unpaired(d) == where
