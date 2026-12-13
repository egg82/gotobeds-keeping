"""`serious` on a case and `harms` on a reply (docs/decisions/counter.md, "A serious case let down is echoed by its
ailment"): which shipped cases and replies carry them, the ailment a serious case is keyed on, and where each may be
written."""
import json
from functools import cache
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.content import cases_from_data
from gotobeds_app.content.cases import serious_of
from gotobeds_app.content.customers.serious import check_serious
from gotobeds_app.content.load import DATA
from gotobeds_app.services import shipped

RULED = {"hands_festered": "festered", "hands_festered_green": "festered", "hands_festered_harvest": "festered",
         "hands_bite_green": "festered", "hands_sting_harvest": "festered", "cough_feverish": "chest_fever",
         "cough_feverish_green": "chest_fever", "cough_feverish_harvest": "chest_fever", "tooth_abscess": "abscess",
         "tooth_abscess_green": "abscess", "tooth_abscess_harvest": "abscess", "ankles_swollen_harvest": "dropsy"}
"""The design ruling on #1086: the twelve serious cases, each with its truth condition."""


@cache
def _raw(kind: str) -> list[dict[str, Any]]:
    return json.loads((DATA / f"{kind}.json").read_text(encoding="utf-8"))


def _case(case: str) -> dict[str, Any]:
    return next(c for c in _raw("cases") if c["id"] == case)


def test_the_ruled_cases_are_serious_and_keyed_on_their_truth_condition() -> None:
    world = shipped().world()
    assert {c: d.ailment for c, d in world.cases.items() if d.ailment is not None} == RULED
    assert len(world.cases) > len(RULED), "control: ordinary cases exist and read no ailment"


def test_foxglove_for_ivy_is_the_one_harming_reply() -> None:
    content = shipped().world().content
    assert {(v.id, o) for v in content.visits for o, r in v.on_outcome.items() if r.harms} == {
        ("ivy_ankles_standing_harvest", "gave_foxglove")}
    amos = content.visit_by_id["amos_ankles_swollen_harvest"]
    assert any(o == "gave_foxglove" and not r.harms for o, r in amos.on_outcome.items()), "foxglove is right for Amos"


def test_serious_is_read_off_the_case_and_must_be_true() -> None:
    plain = {k: v for k, v in _case("hands_festered").items() if k != "serious"}
    assert serious_of([{**plain, "serious": True}]) == {"hands_festered"}
    assert "hands_festered" in cases_from_data([{**plain, "serious": True}])
    with pytest.raises(engine.ContentFormatError) as e:
        serious_of([{**plain, "serious": False}])
    assert (e.value.where, e.value.reason) == ("cases[0].serious", "bad_value")


def test_harms_must_be_true_on_a_reply_that_misses_the_real_problem() -> None:
    visit = next(v for v in _raw("visits") if v["id"] == "ivy_ankles_standing_harvest")
    harming = visit["on_outcome"]["gave_foxglove"]
    real = next(o for o, r in visit["on_outcome"].items() if r["meets"] == "real_problem")
    for outcome, reply in ((real, {**visit["on_outcome"][real], "harms": True}), ("gave_foxglove", {**harming, "harms": False})):
        with pytest.raises(engine.ContentFormatError) as e:
            engine.visit_from_data({**visit, "on_outcome": {**visit["on_outcome"], outcome: reply}})
        assert e.value.where.endswith(f"on_outcome.{outcome}.harms")


def test_serious_lives_only_on_a_case_and_harms_only_on_a_reply() -> None:
    visit = next(v for v in _raw("visits") if v["id"] == "ivy_ankles_standing_harvest")
    with pytest.raises(engine.ContentFormatError):
        engine.visit_from_data({**visit, "serious": True})
    with pytest.raises(engine.ContentFormatError):
        cases_from_data([{**_case("hands_festered"), "harms": True}])


def test_serious_on_a_case_no_pool_visit_comes_with_is_refused() -> None:
    lib = shipped()
    serious = frozenset(RULED)
    assert list(check_serious(lib.content, lib.cases, serious)) == [], "control: the ruled set passes"
    found = list(check_serious(lib.content, lib.cases, serious | {"abner_maud_dropsy"}))
    assert [(p.where, p.reason) for p in found] == [("cases.abner_maud_dropsy.serious", "not_pool")]
