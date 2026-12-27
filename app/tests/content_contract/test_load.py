"""`load_content`: the files in a directory in, a checked `Library` out."""
from pathlib import Path

import pytest

from gotobeds_app.content import ContentCheckError, Library, Problem, load_content
from gotobeds_app.engine import ContentFormatError
from tests.calendar_contract.build import cal
from tests.content_contract.build import calendar, data, put, write


def test_a_sound_directory_loads_into_a_library_of_content_cases_and_the_calendar_given(tmp_path: Path) -> None:
    given = calendar()
    lib = load_content(write(data(), tmp_path), given)
    assert isinstance(lib, Library)
    assert [v.id for v in lib.content.visits] == ["ann_visit", "bo_visit"]
    assert list(lib.cases) == ["case_a"] and lib.cases["case_a"].id == "case_a"
    assert lib.calendar is given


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


def test_the_calendar_argument_decides_which_events_exist(tmp_path: Path) -> None:
    write(data(), tmp_path)
    load_content(tmp_path, calendar())
    with pytest.raises(ContentCheckError) as caught:
        load_content(tmp_path, cal("2000-01-01"))
    assert [(p.where, p.reason) for p in caught.value.problems] == [("ingredients[1].from[1]", "unknown_id")]
