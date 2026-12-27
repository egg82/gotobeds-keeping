"""Check 4, cases, and `cases_from_data`: every case solves, used by a visit or not."""
import copy

import pytest

from gotobeds_app.content import cases_from_data
from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import Data, case, data, listing, put


def unsolvable(ident: str = "case_a") -> Data:
    """The case with a truth that does not name one condition: a player could only guess."""
    c = case()
    c["id"] = ident
    c["truth"] = {"f_cough": "no", "f_pale": "yes"}
    return c


def failures(d: Data) -> list[tuple[str, str, tuple[str, ...]]]:
    return [p for p in listing(d) if p[1] == "case_fails"]


def test_solvable_cases_pass() -> None:
    assert failures(data()) == []


def test_a_failing_case_is_case_fails_at_cases_dot_its_id_with_its_failure_codes_in_detail() -> None:
    d = put(data(), ("cases", 0), unsolvable())
    [(where, reason, detail)] = failures(d)
    assert (where, reason) == ("cases.case_a", "case_fails")
    assert isinstance(detail, tuple) and len(detail) >= 1 and all(isinstance(c, str) and c for c in detail)


def test_a_case_no_visit_uses_is_still_checked() -> None:
    d = data()
    d["cases"].append(unsolvable("case_unused"))
    assert [(w, r) for w, r, _ in failures(d)] == [("cases.case_unused", "case_fails")]


def test_an_unknown_key_on_a_case_is_refused_at_its_index() -> None:
    c = case()
    c["colour"] = "red"
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data([case(), c])
    assert (caught.value.where, caught.value.reason) == ("cases[1].colour", "unknown_field")


def test_a_repeated_case_id_is_duplicate_id_at_the_repeats_id() -> None:
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data([case(), copy.deepcopy(case())])
    assert (caught.value.where, caught.value.reason) == ("cases[1].id", "duplicate_id")


def test_a_feature_names_a_ring_content_has_and_one_it_lacks_is_unknown_id_at_that_feature() -> None:
    d = data()
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "calling_back": True, "holders": ["ann"],
                   "source": "draft"}]
    put(d, ("cases", 0, "features", 0, "ring"), "rg")
    assert [p for p in listing(d) if p[0].startswith("cases.")] == []
    put(d, ("cases", 0, "features", 0, "ring"), "nowhere")
    assert [p[:2] for p in listing(d) if p[0].startswith("cases.")] == [("cases.case_a.features[0].ring", "unknown_id")]
