"""Check 4, cases, and `cases_from_data`: every case solves, used by a visit or not."""
import copy
from typing import Any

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


def test_the_same_defect_reports_the_same_codes_in_the_same_order_whatever_the_case_id() -> None:
    d = data()
    d["cases"].append(unsolvable("case_b"))
    d["cases"].append(unsolvable("case_c"))
    (_, _, first), (_, _, second) = failures(d)
    assert first == second


def test_a_case_no_visit_uses_is_still_checked() -> None:
    d = data()
    d["cases"].append(unsolvable("case_unused"))
    assert [(w, r) for w, r, _ in failures(d)] == [("cases.case_unused", "case_fails")]


def test_every_failing_case_is_reported_in_data_order() -> None:
    d = data()
    d["cases"] = [unsolvable("case_z"), case(), unsolvable("case_b")]
    assert [w for w, _, _ in failures(d)] == ["cases.case_z", "cases.case_b"]


def test_an_unused_passing_case_adds_no_problem() -> None:
    d = data()
    extra = case()
    extra["id"] = "case_spare"
    d["cases"].append(extra)
    assert listing(d) == []


def test_a_visit_may_use_a_failing_case_and_the_visit_checks_still_run() -> None:
    d = put(data(), ("cases", 0), unsolvable())
    del d["visits"][0]["on_outcome"]["o_tea"]
    got = [(w, r) for w, r, _ in listing(d)]
    assert ("cases.case_a", "case_fails") in got
    assert ("visits[0].on_outcome", "missing_outcome") in got


@pytest.mark.parametrize("junk", [{}, "cases", None, 3])
def test_cases_that_are_not_a_list_are_bad_type_at_cases(junk: Any) -> None:
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data(junk)
    assert (caught.value.where, caught.value.reason) == ("cases", "bad_type")


def test_a_case_that_is_not_an_object_is_bad_type_at_its_index() -> None:
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data([case(), 3])
    assert (caught.value.where, caught.value.reason) == ("cases[1]", "bad_type")


def test_a_case_with_no_id_reports_at_the_case_format_path_under_cases_index() -> None:
    c = case()
    del c["id"]
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data([case(), c])
    assert caught.value.where.startswith("cases[1]")
    assert caught.value.reason == "missing_field"


def test_a_case_format_error_keeps_the_case_formats_own_reason_and_nested_path() -> None:
    c = case()
    c["features"][1]["name"] = ""
    with pytest.raises(ContentFormatError) as caught:
        cases_from_data([c])
    assert caught.value.where == "cases[0].features[1].name"
    assert caught.value.reason == "bad_type"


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


def test_cases_come_back_by_id_in_a_dict_and_the_empty_list_is_an_empty_dict() -> None:
    other = case()
    other["id"] = "case_b"
    got = cases_from_data([case(), other])
    assert list(got) == ["case_a", "case_b"]
    assert cases_from_data([]) == {}


def test_a_feature_names_a_ring_content_has_and_one_it_lacks_is_unknown_id_at_that_feature() -> None:
    d = data()
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "calling_back": True, "holders": ["ann"],
                   "source": "draft"}]
    put(d, ("cases", 0, "features", 0, "ring"), "rg")
    assert [p for p in listing(d) if p[0].startswith("cases.")] == []
    put(d, ("cases", 0, "features", 0, "ring"), "nowhere")
    assert [p[:2] for p in listing(d) if p[0].startswith("cases.")] == [("cases.case_a.features[0].ring", "unknown_id")]
