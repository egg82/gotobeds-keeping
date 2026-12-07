"""A row naming a case family (`content/customers/family_rows.py`, `grids.py`): the family is one a visit's request
opens on, only that family asks the case, and the grid gate never counts the row as read, even when a line points at it."""
from gotobeds_app.content.cases import cases_from_data
from gotobeds_app.content.customers.family_rows import check_family_rows
from gotobeds_app.content.customers.grids import check_grids
from tests.content_contract.build import Data, content, data


def on_pale(family: str) -> Data:
    d = data()
    d["cases"][0]["features"][1]["family"] = family
    return d


def rows(d: Data) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, tuple(p.detail)) for p in check_family_rows(content(d), cases_from_data(d["cases"]))]


def grid(d: Data) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, tuple(p.detail)) for p in check_grids(content(d), cases_from_data(d["cases"]))]


def test_a_row_naming_the_family_that_asks_its_case_passes() -> None:
    assert rows(on_pale("ann_ask")) == []


def test_a_family_no_request_opens_on_is_unknown_and_not_the_askers() -> None:
    where = "cases.case_a.features[1].family"
    assert rows(on_pale("ghost")) == [(where, "unknown_id", ()), (where, "wrong_family", ("ann_visit",))]
    assert rows(on_pale("ann_plain")) == [(where, "unknown_id", ()), (where, "wrong_family", ("ann_visit",))]


def test_the_grid_gate_does_not_count_a_family_row_its_lines_point_at() -> None:
    assert grid(data()) == []
    assert grid(on_pale("ann_ask")) == [("visits[0].request", "grid_open", ("c_tired", "c_sleepless"))]
