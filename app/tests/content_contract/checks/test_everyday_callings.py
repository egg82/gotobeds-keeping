"""Everyday bottles in `callings.json` (docs/decisions/workings.md, "Every working has an everyday form at the counter"):
an `everyday` case has no ring, never uses the fen (no `reach` item, no subject in the fen), is made up by a reply's
`daylight` form `bottle` and never owed by a reply's `calls`, and records its reply's key. The planted Lettice's bottle,
sundew and all, shows the fen check failing. No two cases share an answer (#838): two cases whose winning bottles, read
as item kinds bottom first, have one in common are `same_answer` at the second of them in the file, unless one says
`repeats` the other; a `repeats` naming no case, or one it no longer shares an answer with, fails. The planted controls
are the shipped cases put back as they were, and a stale exemption."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import Problem
from gotobeds_app.content.callings import callings_from_data, check_callings
from gotobeds_app.engine import ContentFormatError
from gotobeds_app.minigames import bottle
from gotobeds_app.services import shipped
from tests.content_contract.build import content, data, put
from tests.content_contract.test_callings import RING, entry
from tests.minigames.bottle.sample import first_data, lettice_data


def everyday(**extra: Any) -> dict[str, Any]:
    return {"everyday": True, "source": "draft", **first_data(), **extra}


def test_an_everyday_case_has_no_ring_and_passes_on_its_own() -> None:
    [(cid, c)] = callings_from_data([everyday()]).items()
    assert (cid, c.ring, c.everyday) == ("first", None, True)
    assert check_callings(content(data()), {cid: c}) == ()


@pytest.mark.parametrize(("given", "where", "reason"), [
    (everyday(ring="r"), "callings[0].ring", "unknown_field"),
    (everyday(everyday="yes"), "callings[0].everyday", "bad_type"),
])
def test_malformed_everyday_cases_are_refused_at_their_path(given: dict[str, Any], where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        callings_from_data([given])
    assert (e.value.where, e.value.reason) == (where, reason)


def test_a_planted_everyday_case_that_reaches_into_the_fen_fails() -> None:
    jory = {"everyday": True, "source": "draft", **lettice_data(), "id": "first"}
    problems = check_callings(content(data()), callings_from_data([jory]))
    reaching = [p.where for p in problems if p.reason == "everyday_reaches"]
    case = bottle.case_from_data(lettice_data())
    expected = ([f"callings[0].items[{j}]" for j, i in enumerate(case.items) if i.kind == "reach"]
                + [f"callings[0].subjects[{j}]" for j, s in enumerate(case.subjects) if s.fen])
    assert reaching == expected and len(reaching) >= 2


def test_a_reply_owes_a_calling_back_only_and_makes_up_an_everyday_bottle_only() -> None:
    both = callings_from_data([everyday(), entry(id="night", outcome="o_tea", repeats="first")])
    at_night = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "calls"), "first"), "rings": [RING]}
    assert Problem("visits[0].on_outcome.o_tea.calls", "everyday_at_night") in check_callings(content(at_night), both)
    wrong = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "night"}), "rings": [RING]}
    assert [p.reason for p in check_callings(content(wrong), both)] == ["not_everyday"]
    mismatched = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "first"}), "rings": [RING]}
    assert [p.reason for p in check_callings(content(mismatched), both)] == ["outcome_mismatch", "outcome_unreplied"]
    missing = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "nope"}), "rings": [RING]}
    assert check_callings(content(missing), both) == ()


def test_the_shipped_everyday_bottles_each_hang_off_one_ask_and_stay_out_of_the_fen() -> None:
    lib = shipped()
    folk = {k: c for k, c in lib.callings.items() if c.everyday}
    made = {r.daylight.case: v for v in lib.content.visits for r in v.on_outcome.values()
            if r.daylight is not None and r.daylight.kind == "bottle"}
    assert len(folk) == 6 and set(made) == set(folk)
    for cid, c in folk.items():
        assert made[cid].kind == "ask" and c.ring is None and bottle.check_case(c.case).ok
        assert not any(i.kind == "reach" for i in c.case.items) and not any(s.fen for s in c.case.subjects)


def twin_problems(*cases: dict[str, Any]) -> tuple[Problem, ...]:
    return check_callings(content(data()), callings_from_data(list(cases)))


def twin(ident: str, **extra: Any) -> dict[str, Any]:
    return {k: v for k, v in everyday(id=ident, outcome=f"{ident}_made", **extra).items() if k != "guide"}


def test_two_cases_with_one_winning_bottle_in_common_are_refused_at_the_later_one() -> None:
    assert twin_problems(twin("a"), twin("b")) == (Problem("callings.b", "same_answer", ("a",)),)


def test_a_case_whose_winners_differ_is_not_a_twin() -> None:
    angry = {"comes": ["band"], "gentle": False}
    assert twin_problems(twin("a"), twin("b", goal=angry, layers=1)) == ()


def test_repeats_exempts_that_one_pair_only() -> None:
    assert twin_problems(twin("a"), twin("b", repeats="a")) == ()
    assert twin_problems(twin("a"), twin("b", repeats="a"), twin("c", repeats="a")) == (Problem("callings.c", "same_answer", ("b",)),)


def test_a_repeats_naming_no_case_is_refused() -> None:
    assert Problem("callings.b.repeats", "unknown_id") in twin_problems(twin("a"), twin("b", repeats="nope"))


def test_a_planted_stale_repeats_is_refused() -> None:
    angry = {"comes": ["band"], "gentle": False}
    assert twin_problems(twin("a"), twin("b", repeats="a", goal=angry, layers=1)) == (Problem("callings.b.repeats", "stale_repeats", ("a",)),)


def test_the_shipped_cases_share_no_answer_except_the_two_marked_repeats() -> None:
    lib = shipped()
    assert {k: c.repeats for k, c in lib.callings.items() if c.repeats} == {"wat_browband": "wilf_step", "ivy_ring": "tom_door", "ivy_hens": "cobb_doorstep"}
    assert [p for p in check_callings(lib.content, lib.callings) if p.reason in ("same_answer", "stale_repeats", "unknown_id")] == []


def test_the_shipped_hob_dairy_turned_gentle_again_is_a_planted_twin() -> None:
    lib = shipped()
    hob = lib.callings["hob_dairy"]
    gentle = replace(hob.case, goal=replace(hob.case.goal, gentle=True), layers=3)
    planted = {**lib.callings, "hob_dairy": replace(hob, case=gentle)}
    found = [p for p in check_callings(lib.content, planted) if p.reason == "same_answer"]
    assert found == [Problem("callings.hob_dairy", "same_answer", ("amos_bell",))]


def test_a_planted_repeats_that_the_shipped_pair_no_longer_shares_is_stale() -> None:
    lib = shipped()
    planted = {**lib.callings, "ivy_ring": replace(lib.callings["ivy_ring"], repeats="amos_bell")}
    found = check_callings(lib.content, planted)
    assert Problem("callings.ivy_ring.repeats", "stale_repeats", ("amos_bell",)) in found
    assert Problem("callings.tom_door", "same_answer", ("ivy_ring",)) in found


def test_the_shipped_cobb_and_ivy_twin_fails_once_its_exemption_is_gone() -> None:
    lib = shipped()
    planted = {**lib.callings, "ivy_hens": replace(lib.callings["ivy_hens"], repeats=None)}
    found = [p for p in check_callings(lib.content, planted) if p.reason == "same_answer"]
    assert found == [Problem("callings.ivy_hens", "same_answer", ("cobb_doorstep",))]
