"""Everyday bottles in `callings.json` (docs/decisions/workings.md, "Every working has an everyday form at the counter"):
an `everyday` case has no ring, never uses the fen (no `reach` item, no subject in the fen), is made up by a reply's
`daylight` form `bottle` on an ask visit and never owed by a reply's `calls`, and records its reply's key. The planted Lettice's bottle,
sundew and all, shows the fen check failing."""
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
    both = callings_from_data([everyday(), entry(id="night", outcome="o_tea")])
    at_night = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "calls"), "first"), "rings": [RING]}
    assert Problem("visits[0].on_outcome.o_tea.calls", "everyday_at_night") in check_callings(content(at_night), both)
    wrong = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "night"}), "rings": [RING]}
    assert [p.reason for p in check_callings(content(wrong), both)] == ["not_ask", "not_everyday"]
    mismatched = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "first"}), "rings": [RING]}
    assert [p.reason for p in check_callings(content(mismatched), both)] == ["not_ask", "outcome_mismatch"]
    missing = {**put(data(), ("visits", 0, "on_outcome", "o_tea", "daylight"), {"kind": "bottle", "case": "nope"}), "rings": [RING]}
    assert check_callings(content(missing), both)[-1] == Problem("visits[0].on_outcome.o_tea.daylight.case", "unknown_id")


def test_the_shipped_everyday_bottles_each_hang_off_one_ask_and_stay_out_of_the_fen() -> None:
    lib = shipped()
    folk = {k: c for k, c in lib.callings.items() if c.everyday}
    made = {r.daylight.case: v for v in lib.content.visits for r in v.on_outcome.values() if r.daylight is not None}
    assert len(folk) == 6 and set(made) == set(folk)
    for cid, c in folk.items():
        assert made[cid].kind == "ask" and c.ring is None and bottle.check_case(c.case).ok
        assert not any(i.kind == "reach" for i in c.case.items) and not any(s.fen for s in c.case.subjects)
