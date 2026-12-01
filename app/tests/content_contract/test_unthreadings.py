"""`unthreadings.json`: the loader reads releasing cases with the ring each releases from when the file is there, refuses
malformed ones at their path, and reports an unknown ring, a case the solver fails and a reply naming an unknown case
or owing a releasing with no due day."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, Problem, load_content
from gotobeds_app.content.unthreadings import check_unthreadings, unthreadings_from_data
from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import GONE, calendar, content, data, put, write
from tests.minigames.unthread.sample import first_data

RING = {"id": "r", "name": "R", "villager": "ann", "threading": "ring_a", "due": "02-05", "holders": ["ann"], "source": "draft"}


def entry(**extra: Any) -> dict[str, Any]:
    return {"ring": "r", **first_data(), **extra}


def with_ring(d: dict[str, Any]) -> dict[str, Any]:
    return {**d, "rings": [RING]}


def releasing(d: dict[str, Any], key: str = "o_tea") -> dict[str, Any]:
    return put(d, ("visits", 0, "on_outcome", key, "releases"), "first")


def test_the_loader_reads_releasing_cases_only_when_the_file_is_there(tmp_path: Path) -> None:
    assert load_content(write(data(), tmp_path / "none"), calendar()).unthreadings == {}
    d = with_ring(releasing(data()))
    directory = write(d, tmp_path / "some")
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "unthreadings.json").write_text(json.dumps([entry()]))
    lib = load_content(directory, calendar())
    assert list(lib.unthreadings) == ["first"] and lib.unthreadings["first"].ring == "r"
    assert set(lib.world().releases) == {"first"}


@pytest.mark.parametrize(("given", "where", "reason"), [
    ({"x": 1}, "unthreadings", "bad_type"),
    (["not a case"], "unthreadings[0]", "bad_type"),
    ([{k: v for k, v in entry().items() if k != "ring"}], "unthreadings[0].ring", "missing_field"),
    ([entry(hours=0)], "unthreadings[0].hours", "too_few"),
    ([entry(), entry()], "unthreadings[1].id", "duplicate_id"),
])
def test_malformed_releasing_cases_are_refused_at_their_path(given: object, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        unthreadings_from_data(given)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_each_problem_is_reported_where_it_is() -> None:
    sound = with_ring(releasing(data()))
    assert check_unthreadings(content(sound), unthreadings_from_data([entry()])) == ()
    unknown_ring = unthreadings_from_data([entry(ring="nope")])
    assert check_unthreadings(content(sound), unknown_ring) == (Problem("unthreadings[0].ring", "unknown_id"),)
    spare = unthreadings_from_data([entry(hours=2)])
    assert check_unthreadings(content(sound), spare) == (Problem("unthreadings.first", "case_fails", ("hours_to_spare",)),)
    assert check_unthreadings(content(sound), {}) == (Problem("visits[0].on_outcome.o_tea.releases", "unknown_id"),)
    undue = put(with_ring(releasing(data())), ("visits", 0, "due_in_days"), GONE)
    assert check_unthreadings(content(undue), unthreadings_from_data([entry()])) == (
        Problem("visits[0].on_outcome.o_tea.releases", "owes_without_due"),)


def test_the_loader_raises_what_the_check_finds(tmp_path: Path) -> None:
    d = with_ring(releasing(data()))
    directory = write(d, tmp_path)
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "unthreadings.json").write_text(json.dumps([entry(ring="nope")]))
    with pytest.raises(ContentCheckError) as e:
        load_content(directory, calendar())
    assert Problem("unthreadings[0].ring", "unknown_id") in e.value.problems


def test_a_reply_releasing_and_working_is_refused_as_conflicting() -> None:
    d = put(with_ring(releasing(data())), ("visits", 0, "on_outcome", "o_tea", "works"), "r")
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tea", "conflicting_fields")
