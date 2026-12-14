"""A base and its variants (`content/variants/checks.py`): a variant is a known scene placed where its base is, in one
group only, with a `when`; a base lists no states of a beat its variants key; a request line's variants point at the
same clues as their base. Each rule against a clean group that passes it."""
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, check_content, load_content
from gotobeds_app.content.openings.checks import check_openings
from gotobeds_app.content.openings.requests import check_requests
from gotobeds_app.content.variants.checks import check_variants
from gotobeds_app.content.variants.reads import with_reads
from gotobeds_app.content.when_checks import beat_states
from tests.content_contract.build import calendar, content, data, entry, line, put, span, write

TEA = {"beat": "ann_visit", "is": ["o_tea"]}
CAST = {"cast": [], "lines": ["shop_says"], "source": "draft"}


def _group(**base: Any) -> dict[str, Any]:
    d = data()
    d["scenes"] += [{"id": "tea", **CAST, "when": TEA}, {"id": "base", **CAST, "variants": ["tea"], **base}]
    d["days"]["played"][0]["night"] = ["tea", "base"]
    return d


def _found(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_variants(content(d))]


def test_a_clean_group_passes_and_the_loader_runs_the_check(tmp_path: Path) -> None:
    assert _found(_group()) == []
    assert load_content(write(_group(), tmp_path / "clean"), calendar()).content.scene_by_id["base"].variants == ("tea",)
    with pytest.raises(ContentCheckError) as e:
        load_content(write(_group(variants=["nope"]), tmp_path / "bad"), calendar())
    assert ("scenes[2].variants[0]", "unknown_id") in [(p.where, p.reason) for p in e.value.problems]


def test_a_variant_is_a_known_scene() -> None:
    assert _found(_group(variants=["nope"])) == [("scenes[2].variants[0]", "unknown_id")]


def test_a_variant_is_placed_where_its_base_is() -> None:
    d = _group()
    d["days"]["played"][0]["night"] = ["base"]
    d["days"]["played"][0]["afternoon"].append("tea")
    assert _found(d) == [("scenes[2].variants[0]", "variant_not_beside_base")]


def test_a_variant_is_in_one_group_only() -> None:
    d = _group()
    d["scenes"].append({"id": "again", **CAST, "variants": ["tea"]})
    d["days"]["played"][0]["night"].append("again")
    assert _found(d) == [("scenes[3].variants[0]", "variant_twice")]
    assert ("scenes[2].variants[1]", "variant_twice") in _found(_group(variants=["tea", "base"]))


def test_a_variant_carries_a_when() -> None:
    d = _group()
    del d["scenes"][1]["when"]
    assert _found(d) == [("scenes[2].variants[0]", "variant_without_when")]


def test_a_base_lists_no_states_of_a_beat_its_variants_key() -> None:
    assert _found(_group(when={"beat": "ann_visit", "is": ["none"]})) == [("scenes[2].when", "base_steps_aside_by_hand")]
    assert _found(_group(when=[{"slept": "today", "is": ["awake"]}, {"beat": "ann_visit", "is": ["none"]}])) == [
        ("scenes[2].when[1]", "base_steps_aside_by_hand")]
    assert _found(_group(when={"slept": "today", "is": ["awake"]})) == []


def test_a_base_whose_variants_name_every_state_never_comes() -> None:
    d = _group(when={"beat": "ann_visit", "is": ["o_tea"]})
    d["scenes"][1]["when"] = {"beat": "ann_visit", "is": ["o_tea", "o_tonic"]}
    assert _found(d) == [("scenes[2].when", "base_steps_aside_by_hand")]
    assert ("scenes[2].variants", "base_never_comes") in [(p.where, p.reason) for p in check_variants(with_reads(content(d), {}, {}, {}))]
    every = _group()
    every["scenes"][1]["when"] = {"beat": "ann_visit", "is": sorted(beat_states(content(every), {}, {}, "ann_visit", {}))}
    assert [(p.where, p.reason) for p in check_variants(with_reads(content(every), {}, {}, {}))] == [("scenes[2].variants", "base_never_comes")]
    assert _found(_group()) == []


def _shared(base: Any, variant: Any) -> dict[str, Any]:
    d = _group(when=base)
    d["scenes"][1]["when"] = [TEA, *variant]
    return d


def test_a_condition_the_base_and_its_variant_share_exactly_is_not_stepped_aside() -> None:
    left = {"beat": "bo_visit", "is": ["left", "unmet"]}
    d = _shared(left, [{"beat": "bo_visit", "is": ["unmet", "left"]}])
    assert _found(d) == []
    assert [(p.where, p.reason) for p in check_variants(with_reads(content(d), {}, {}, {}))] == []
    assert _found(_shared([left, {"beat": "ann_visit", "is": ["none"]}], [left])) == [("scenes[2].when[1]", "base_steps_aside_by_hand")]


def test_a_partial_overlap_is_refused() -> None:
    d = _shared({"beat": "bo_visit", "is": ["left", "unmet"]}, [{"beat": "bo_visit", "is": ["unmet"]}])
    assert _found(d) == [("scenes[2].when", "base_steps_aside_by_hand")]


def test_a_condition_not_every_variant_carries_is_not_shared() -> None:
    d = _shared({"beat": "bo_visit", "is": ["left", "unmet"]}, [{"beat": "bo_visit", "is": ["left", "unmet"]}])
    d["scenes"] += [{"id": "tea2", **CAST, "when": {"beat": "ann_visit", "is": ["o_tonic"]}}]
    d["scenes"][2]["variants"] = ["tea", "tea2"]
    d["days"]["played"][0]["night"] = ["tea", "tea2", "base"]
    assert _found(d) == [("scenes[2].when", "base_steps_aside_by_hand")]


def test_a_shared_condition_on_a_line_group_is_not_stepped_aside() -> None:
    left = {"beat": "bo_visit", "is": ["left", "unmet"]}
    d = _lines(left)
    for visit, field in (("ann_visit", "request"), ("bo_visit", "opening")):
        entry(d, "visits", visit)[field][-1]["variants"][0]["when"] = [TEA, left]
    assert _found(d) == []


def _lines(base_when: Any = None, points: bool = True) -> dict[str, Any]:
    d = data()
    d["lines"] += [line("pale_now", "ann", spans=[span("She's gone pale now", ("feature", "f_pale"))]),
                   line("pale_still", "ann", spans=[span("She's still pale", *([("feature", "f_pale")] if points else []))])]
    group = {"line": "pale_still", "variants": [{"line": "pale_now", "when": TEA}], **({"when": base_when} if base_when else {})}
    entry(d, "visits", "ann_visit")["request"] = ["ann_ask", "ann_plain", group]
    put(entry(d, "visits", "bo_visit"), ("opening",), ["bo_hi", {"line": "shop_says", "variants": [{"line": "bo_hi", "when": TEA}],
                                                                **({"when": base_when} if base_when else {})}])
    return d


def test_a_line_group_passes_and_its_lines_are_not_held_to_the_hand_pairing() -> None:
    assert _found(_lines()) == []
    assert list(check_requests(content(_lines()), {}, {}, {})) == []


def test_a_base_line_lists_no_states_of_a_beat_its_variants_key() -> None:
    assert _found(_lines({"beat": "ann_visit", "is": ["none"]})) == [("visits[0].request[2].when", "base_steps_aside_by_hand"),
                                                                    ("visits[1].opening[1].when", "base_steps_aside_by_hand")]


def test_a_request_variant_points_at_its_bases_clues() -> None:
    assert _found(_lines(points=False)) == [("visits[0].request[2].variants[0]", "variant_points_elsewhere")]


def test_a_bad_variant_line_is_reported_where_it_was_written() -> None:
    d = _lines()
    entry(d, "visits", "ann_visit")["request"][2]["variants"].append({"line": "no_line", "when": TEA})
    entry(d, "visits", "bo_visit")["opening"][1]["variants"][0]["when"] = {"beat": "no_beat", "is": ["none"]}
    c = content(d)
    found = [(p.where, p.reason) for p in (*check_content(c, calendar(), {}), *check_openings(c))]
    assert ("visits[0].request[2].variants[1]", "unknown_id") in found
    assert ("visits[1].opening[1].variants[0].when.beat", "unknown_id") in found
