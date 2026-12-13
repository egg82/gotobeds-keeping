"""A mix's row may carry a `when` on beats' results (`model_endings.py`), which must hold beside its ways for the mix to
play (`engine/endings/pick.py`); otherwise the top patron's ending plays with the second at the door. Boots that fit
uses it for Kit still kept when Wat's arc ends."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import ContentFormatError, Hung, calendar_from_data, ending, endings_from_data
from tests.ending_contract.build import DAY, ENDINGS, calendar_data, on, world
from tests.ending_contract.test_content import placed_on


def _endings(when: Any, kind: str = "mix") -> dict[str, Any]:
    rows = [{**e, "when": when} if e["id"] == "ab_mix" else e for e in ENDINGS["endings"]]
    if kind != "mix":
        rows = [{**e, "when": when} if e["id"] == "a_own" else e for e in ENDINGS["endings"]]
    return {**ENDINGS, "endings": rows}


def _picked(when: Any, result: str) -> tuple[str, str | None]:
    w = world(_endings(when))
    reached = ending(on(trust={"a": 4, "b": 4}, finished={"a": 1, "b": 2}, results=(("a_ill", result),)), w)
    assert reached is not None
    return reached.id, reached.door


def test_the_mix_plays_while_its_row_s_when_holds_and_otherwise_the_top_patron_s_ending_with_the_second_at_the_door():
    assert _picked({"beat": "a_ill", "is": ["cured"]}, "cured") == ("ab_mix", None)
    assert _picked({"beat": "a_ill", "is": ["cured"]}, "asked") == ("a_own", "b")
    assert _picked([{"beat": "a_ill", "is": ["cured", "asked"]}, {"beat": "r_cold", "is": ["unmet"]}], "asked") == ("ab_mix", None)


def test_a_mix_row_may_wait_on_where_a_ring_stands():
    when = [{"beat": "a_ill", "is": ["cured"]}, {"ring": "r", "is": ["hung"]}]
    rows = [{**e, "when": when} if e["id"] == "ab_mix" else e for e in ENDINGS["endings"]]
    w = world({**ENDINGS, "endings": rows})
    state = on(trust={"a": 4, "b": 4}, finished={"a": 1, "b": 2}, results=(("a_ill", "cured"),))
    reached = [ending(replace(state, wall=wall), w) for wall in ((Hung("r", 400),), ())]
    assert [r.id for r in reached if r is not None] == ["ab_mix", "a_own"]


@pytest.mark.parametrize(("when", "kind"), [({"beat": "a_ill", "is": ["cured"]}, "patron"),
                                            ({"trust": "a", "is": ["close"]}, "mix")])
def test_a_when_on_a_kind_other_than_a_mix_or_on_anything_but_a_beat_is_refused(when: Any, kind: str):
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data(_endings(when, kind), "endings")
    assert raised.value.reason == "bad_value" and raised.value.where.endswith(".when")


def test_the_checks_name_a_beat_that_is_no_visit_or_scene():
    calendar = calendar_from_data(calendar_data())
    def problems(when: Any) -> list[tuple[str, str]]:
        content = replace(world().content, days=placed_on(DAY), endings=endings_from_data(_endings(when)))
        return [(p.where, p.reason) for p in check_endings(content, calendar)]
    assert problems({"beat": "a_ill", "is": ["cured"]}) == []
    assert problems({"beat": "nope", "is": ["cured"]}) == [("endings.endings[4].when", "unknown_id")]
