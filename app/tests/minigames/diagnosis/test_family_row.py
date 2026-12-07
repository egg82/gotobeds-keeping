"""A feature can name a case family whose record is its evidence (docs/decisions/counter.md, "A row can be answered from
the book"): the format reads it, and the solver fails a case that needs that row to leave its one condition standing."""
import copy
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import CaseFormatError, case_from_data, check_case
from tests.minigames.diagnosis.sample import base_data


def with_family(feature: str, family: Any = "fam_ask") -> dict[str, Any]:
    data = copy.deepcopy(base_data())
    for f in data["features"]:
        if f["id"] == feature:
            f["family"] = family
    return data


def test_the_format_reads_a_family_and_refuses_one_that_is_not_text() -> None:
    case = case_from_data(with_family("c"))
    assert [f.family for f in case.features] == [None, None, "fam_ask", None]
    for bad in ("", 3, None):
        with pytest.raises(CaseFormatError) as e:
            case_from_data(with_family("c", bad))
        assert (e.value.where, e.value.reason) == ("features[2].family", "bad_type")


def test_a_family_row_the_others_can_do_without_passes() -> None:
    assert check_case(case_from_data(with_family("c"))).ok


def test_a_family_row_the_reading_needs_fails_family_needed() -> None:
    v = check_case(case_from_data(with_family("a")))
    assert v.failures == ("family_needed",), "without a, Z stands beside X"
    assert check_case(case_from_data(with_family("b"))).failures == ("family_needed",)
