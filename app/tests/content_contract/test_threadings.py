"""`threadings.json`: the loader reads ring threading cases into the Library, refuses malformed ones at their path, and
reports a case the solver fails as a content problem."""
from pathlib import Path

import pytest

from gotobeds_app.content import ContentCheckError, Problem, check_threadings, load_content, threadings_from_data
from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import calendar, data, put, threading, write


def test_the_loader_reads_threadings_by_id(tmp_path: Path) -> None:
    lib = load_content(write(data(), tmp_path), calendar())
    assert list(lib.threadings) == ["ring_a"] and lib.threadings["ring_a"].places == 3


@pytest.mark.parametrize(("given", "where", "reason"), [
    ({"x": 1}, "threadings", "bad_type"),
    ([{**threading(), "places": 1}], "threadings[0].places", "too_few"),
    ([threading(), threading()], "threadings[1].id", "duplicate_id"),
    (["not a case"], "threadings[0]", "bad_type"),
    ([{**threading(), "everyday": True, "subjects": [{"id": "s", "name": "S"}, {"id": "t", "name": "T"}],
       "side": {"subject": "t", "holds": {"fast": "o_kept_t"}}}], "threadings[0].side", "bad_value"),
])
def test_malformed_threadings_are_refused_at_their_path(given: object, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        threadings_from_data(given)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_a_case_the_solver_fails_is_a_problem_the_loader_raises(tmp_path: Path) -> None:
    d = put(data(), ("threadings", 0, "charms", 1, "kind"), "free")
    expect = (Problem("threadings.ring_a", "case_fails", ("no_winner", "unreachable_hold")),)
    assert check_threadings(threadings_from_data(d["threadings"])) == expect
    with pytest.raises(ContentCheckError) as e:
        load_content(write(d, tmp_path), calendar())
    assert e.value.problems == expect


def test_a_missing_threadings_file_is_an_error_not_an_empty_list(tmp_path: Path) -> None:
    write(data(), tmp_path)
    (tmp_path / "threadings.json").unlink()
    with pytest.raises(FileNotFoundError):
        load_content(tmp_path, calendar())
