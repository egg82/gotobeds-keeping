"""A feature can name a case family whose record is its evidence (docs/decisions/counter.md, "A row can be answered from
the book"). Such a row is evidence only: no condition's `has` or truth names it, it cannot be marked, and the solver
reads the case from the other rows, so a case that leans on it fails like any table with too little to read."""
import copy
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import CaseFormatError, Plan, Refused, case_from_data, check_case, pencil, reading
from tests.minigames.diagnosis.sample import base_data


def evidence(feature: str, family: Any = "fam_ask") -> dict[str, Any]:
    """`base_data()` with `feature` made an evidence-only row naming `family`, dropped from every `has` and the truth."""
    data = copy.deepcopy(base_data())
    for f in data["features"]:
        if f["id"] == feature:
            f["family"] = family
    for c in data["conditions"]:
        del c["has"][feature]
    del data["truth"][feature]
    return data


def test_the_format_reads_a_family_row_and_refuses_one_that_is_not_text() -> None:
    case = case_from_data(evidence("c"))
    assert [f.family for f in case.features] == [None, None, "fam_ask", None]
    assert case.marked == ("a", "b", "d")
    for bad in ("", 3, None):
        with pytest.raises(CaseFormatError) as e:
            case_from_data(evidence("c", bad))
        assert (e.value.where, e.value.reason) == ("features[2].family", "bad_type")


def test_an_evidence_row_named_in_a_has_or_the_truth_is_refused() -> None:
    in_has = evidence("c")
    in_has["conditions"][0]["has"]["c"] = "either"
    with pytest.raises(CaseFormatError) as e:
        case_from_data(in_has)
    assert (e.value.where, e.value.reason) == ("conditions[0].has.c", "unknown_id")
    in_truth = evidence("c")
    in_truth["truth"]["c"] = "yes"
    with pytest.raises(CaseFormatError) as e:
        case_from_data(in_truth)
    assert (e.value.where, e.value.reason) == ("truth.c", "unknown_id")


def test_an_evidence_row_cannot_be_marked_and_the_reading_never_looks_at_it() -> None:
    case = case_from_data(evidence("c"))
    with pytest.raises(Refused) as e:
        pencil(case, Plan(), "c", "yes")
    assert e.value.reason == "not_markable"
    assert reading(case, pencil(case, Plan(), "a", "yes")).surviving == ("X", "Y")


def test_a_case_read_from_its_other_rows_passes_and_one_that_leans_on_the_evidence_row_fails() -> None:
    v = check_case(case_from_data(evidence("c")))
    assert v.ok and (v.min_reading, v.required_reading) == (2, 2), "two of the three markable rows"
    assert "many_conditions" in check_case(case_from_data(evidence("a"))).failures, "with a only a record, Z stands beside X"
