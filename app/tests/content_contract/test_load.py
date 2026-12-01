"""`load_content`: the files in a directory in, a checked `Library` out; and the shipped day-one data loads."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import (
    ContentCheckError,
    Library,
    Problem,
    cases_from_data,
    check_content,
    load_calendar,
    load_content,
)
from gotobeds_app.engine import CONTENT_KINDS, ContentFormatError
from tests.calendar_contract.build import cal
from tests.content_contract.build import calendar, content, data, put, write


def test_a_sound_directory_loads_into_a_library_of_content_cases_and_the_calendar_given(tmp_path: Path) -> None:
    given = calendar()
    lib = load_content(write(data(), tmp_path), given)
    assert isinstance(lib, Library)
    assert [v.id for v in lib.content.visits] == ["ann_visit", "bo_visit"]
    assert list(lib.cases) == ["case_a"] and lib.cases["case_a"].id == "case_a"
    assert lib.calendar is given


def test_the_loaded_cases_are_read_only(tmp_path: Path) -> None:
    lib = load_content(write(data(), tmp_path), calendar())
    with pytest.raises(TypeError):
        writable: Any = lib.cases
        writable["other"] = lib.cases["case_a"]


def test_each_kind_is_read_from_its_own_file(tmp_path: Path) -> None:
    assert set(CONTENT_KINDS) == {"villagers", "ingredients", "remedies", "recipes", "lines", "visits", "scenes", "days"}
    d = data()
    write(d, tmp_path)
    (tmp_path / "remedies.json").write_text(json.dumps([{"id": "salve", "name": "Salve", "source": "draft"}]))
    d["visits"][1]["wants"] = ["salve"]
    (tmp_path / "visits.json").write_text(json.dumps(d["visits"]))
    assert [r.id for r in load_content(tmp_path, calendar()).content.remedies] == ["salve"]


def test_malformed_data_raises_content_format_error_with_the_path_inside_its_file(tmp_path: Path) -> None:
    write(put(data(), ("villagers", 0, "role"), "boss"), tmp_path)
    with pytest.raises(ContentFormatError) as caught:
        load_content(tmp_path, calendar())
    assert (caught.value.where, caught.value.reason) == ("villagers[0].role", "bad_value")


@pytest.mark.parametrize("kind, junk, where", [("villagers", {}, "villagers"), ("days", [], "days"),
                                               ("cases", {}, "cases"), ("visits", "none", "visits")])
def test_a_file_of_the_wrong_json_type_is_bad_type_at_its_kind(tmp_path: Path, kind: str, junk: object,
                                                                where: str) -> None:
    write(data(), tmp_path)
    (tmp_path / f"{kind}.json").write_text(json.dumps(junk))
    with pytest.raises(ContentFormatError) as caught:
        load_content(tmp_path, calendar())
    assert (caught.value.where, caught.value.reason) == (where, "bad_type")


def test_a_bad_case_in_cases_json_is_a_format_error_under_cases_index(tmp_path: Path) -> None:
    d = data()
    del d["cases"][0]["truth"]
    write(d, tmp_path)
    with pytest.raises(ContentFormatError) as caught:
        load_content(tmp_path, calendar())
    assert (caught.value.where, caught.value.reason) == ("cases[0].truth", "missing_field")


def test_sound_shape_that_fails_a_check_raises_content_check_error_holding_every_problem(tmp_path: Path) -> None:
    d = data()
    put(d, ("lines", 5, "speaker"), "nobody")
    d["days"]["unplaced"] = []
    write(d, tmp_path)
    with pytest.raises(ContentCheckError) as caught:
        load_content(tmp_path, calendar())
    problems = caught.value.problems
    assert all(isinstance(p, Problem) for p in problems)
    assert [(p.where, p.reason) for p in problems] == [("lines[5].speaker", "unknown_id"),
                                                       ("visits[1]:bo_hi", "wrong_speaker"),
                                                       ("scenes[0]", "unplaced")]


def test_the_loader_reports_what_check_content_reports(tmp_path: Path) -> None:
    d = put(data(), ("ingredients", 1, "from", 1, "event"), "no_such_event")
    lib_problems = pytest.raises(ContentCheckError, load_content, write(d, tmp_path), calendar()).value.problems
    assert lib_problems == check_content(content(d), calendar(), cases_from_data(d["cases"]))


def test_the_calendar_argument_decides_which_events_exist(tmp_path: Path) -> None:
    write(data(), tmp_path)
    load_content(tmp_path, calendar())
    with pytest.raises(ContentCheckError) as caught:
        load_content(tmp_path, cal("2000-01-01"))
    assert [(p.where, p.reason) for p in caught.value.problems] == [("ingredients[1].from[1]", "unknown_id")]


def test_without_a_calendar_the_shipped_one_is_used(tmp_path: Path) -> None:
    d = put(data(), ("ingredients", 1, "from", 1, "event"), "carter")  # an event the shipped calendar has
    lib = load_content(write(d, tmp_path))
    assert lib.calendar == load_calendar()
    with pytest.raises(ContentCheckError):
        load_content(write(put(data(), ("ingredients", 1, "from", 1, "event"), "no_such_event"), tmp_path / "x"))
