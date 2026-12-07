"""The grid gate on a dilemma (`content/customers/grids.py`): a case marked `dilemma` must leave exactly two conditions
standing from what its visit says, and every other case exactly one, so the gate fails in both directions."""
from typing import Any

from gotobeds_app.content.cases import cases_from_data
from gotobeds_app.content.customers.grids import check_grids
from tests.content_contract.build import Data, content, data, line, span


def grid(d: Data, **case: Any) -> list[tuple[str, str, tuple[str, ...]]]:
    """The grid gate's findings for `d`, its case changed by `case` (top-level fields)."""
    d["cases"][0].update(case)
    return [(p.where, p.reason, tuple(p.detail)) for p in check_grids(content(d), cases_from_data(d["cases"]))]


def two_true() -> Data:
    """`data()` with Low agreeing with the truth, so the request's two features leave Low and Sleepless standing."""
    d = data()
    d["cases"][0]["conditions"][1]["has"] = {"f_cough": "either", "f_pale": "either"}
    return d


def test_a_dilemma_whose_lines_leave_two_standing_passes() -> None:
    assert grid(two_true(), dilemma=True) == []


def test_two_standing_on_a_case_not_marked_dilemma_is_grid_open() -> None:
    assert grid(two_true()) == [("visits[0].request", "grid_open", ("c_low", "c_sleepless"))]


def test_a_dilemma_whose_lines_leave_one_standing_is_grid_open() -> None:
    assert grid(data(), dilemma=True) == [("visits[0].request", "grid_open", ("c_sleepless",))]


def test_a_dilemma_whose_lines_leave_three_standing_is_grid_open() -> None:
    d = two_true()
    d["lines"][0] = line("ann_ask", "ann", spans=[span("Something "), span("for her", ("condition", "c_tired"))])
    assert grid(d, dilemma=True) == [("visits[0].request", "grid_open", ("c_tired", "c_low", "c_sleepless"))]
