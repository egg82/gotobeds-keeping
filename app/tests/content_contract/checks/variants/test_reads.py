"""A base scene reads its own `when` with each beat its variants key narrowed to the states no variant names
(`content/variants/reads.py`), the plainest first; a scene with no variants reads its own `when`."""
from typing import Any

from gotobeds_app.content.variants.reads import with_reads
from gotobeds_app.engine import Content, read_when
from tests.content_contract.build import content, data

TEA = {"beat": "ann_visit", "is": ["o_tea"]}


def _read(base_when: Any = None) -> tuple[Content, Any]:
    d = data()
    cast = {"cast": [], "lines": ["shop_says"], "source": "draft"}
    d["scenes"] += [{"id": "tea", **cast, "when": TEA},
                    {"id": "base", **cast, "variants": ["tea"], **({"when": base_when} if base_when else {})}]
    c = with_reads(content(d), {}, {}, {})
    return c, read_when(c, c.scene_by_id["base"])


def test_a_base_reads_the_states_its_variants_leave() -> None:
    c, when = _read()
    assert when is not None and [(x.beat, x.states) for x in when.conditions] == [
        ("ann_visit", ("declined", "none", "unmet", "o_cordial", "o_tonic", "open"))]
    assert read_when(c, c.scene_by_id["tea"]) == c.scene_by_id["tea"].when
    assert read_when(c, c.scene_by_id["dusk"]) is None


def test_a_base_keyed_on_the_same_beat_keeps_only_its_own_states_of_it() -> None:
    _, when = _read([{"beat": "ann_visit", "is": ["o_tea", "o_tonic", "none"]}, {"slept": "today", "is": ["awake"]}])
    assert when is not None and [(x.beat, x.states) for x in when.conditions] == [("ann_visit", ("none", "o_tonic")), (None, ("awake",))]


def _shared(base: Any, variant: Any) -> tuple[Content, Any]:
    d = data()
    cast = {"cast": [], "lines": ["shop_says"], "source": "draft"}
    d["scenes"] += [{"id": "tea", **cast, "when": [TEA, *variant]}, {"id": "base", **cast, "variants": ["tea"], "when": base}]
    c = with_reads(content(d), {}, {}, {})
    return c, read_when(c, c.scene_by_id["base"])


def test_a_condition_the_base_and_its_variant_share_exactly_is_read_intersected_not_subtracted() -> None:
    _, when = _shared({"beat": "bo_visit", "is": ["left", "unmet"]}, [{"beat": "bo_visit", "is": ["unmet", "left"]}])
    assert when is not None and [(x.beat, x.states) for x in when.conditions] == [
        ("bo_visit", ("left", "unmet")), ("ann_visit", ("declined", "none", "unmet", "o_cordial", "o_tonic", "open"))]


def test_a_partial_overlap_is_still_stepped_aside() -> None:
    _, when = _shared({"beat": "bo_visit", "is": ["left", "unmet"]}, [{"beat": "bo_visit", "is": ["unmet"]}])
    assert when is not None and [(x.beat, x.states) for x in when.conditions][0] == ("bo_visit", ("left",))
