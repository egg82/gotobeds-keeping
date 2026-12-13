"""`callings.json`: the loader reads the calling cases when the file is there, refuses malformed ones at their path, and
reports a ring that is unknown or not held by the water, an unknown ingredient, a case the solver fails, and a reply
naming an unknown case or owing a calling back with no due day. The shipped First passes, marked a draft."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, Problem, load_content
from gotobeds_app.services import shipped
from gotobeds_app.content.callings import callings_from_data, check_callings
from gotobeds_app.engine import ContentFormatError
from gotobeds_app.minigames import bottle
from tests.content_contract.build import GONE, calendar, content, data, lapse_echo, put, write
from tests.minigames.bottle.sample import first_data, lettice_data

RING = {"id": "r", "name": "R", "subject": "R", "strip": "R", "villager": "ann", "kept": None, "calling_back": True, "holders": ["ann"], "source": "draft"}
SUNDEW = {"id": "sundew", "name": "Sundew", "from": [{"kind": "forage", "villager": "ann"}], "source": "draft"}


def entry(**extra: Any) -> dict[str, Any]:
    return {"ring": "r", "source": "draft", **first_data(), **extra}


def calling(d: dict[str, Any], key: str = "o_tea", case: str = "first") -> dict[str, Any]:
    return {**put(d, ("visits", 0, "on_outcome", key, "calls"), case), "rings": [RING]}


def test_the_loader_reads_calling_cases_only_when_the_file_is_there(tmp_path: Path) -> None:
    assert load_content(write(data(), tmp_path / "none"), calendar()).callings == {}
    d = lapse_echo(calling(data()))
    directory = write(d, tmp_path / "some")
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "callings.json").write_text(json.dumps([entry()]))
    lib = load_content(directory, calendar())
    assert list(lib.callings) == ["first"] and lib.callings["first"].ring == "r"
    assert set(lib.world().callings) == {"first"}


@pytest.mark.parametrize(("given", "where", "reason"), [
    ({}, "callings", "bad_type"),
    (["not a case"], "callings[0]", "bad_type"),
    ([{k: v for k, v in entry().items() if k != "ring"}], "callings[0].ring", "missing_field"),
    ([entry(ring=3)], "callings[0].ring", "bad_type"),
    ([{k: v for k, v in entry().items() if k != "source"}], "callings[0].source", "missing_field"),
    ([entry(source="guess")], "callings[0].source", "bad_value"),
    ([entry(layers=9)], "callings[0].layers", "too_many"),
    ([entry(), entry()], "callings[1].id", "duplicate_id"),
])
def test_malformed_calling_cases_are_refused_at_their_path(given: object, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        callings_from_data(given)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_each_problem_is_reported_where_it_is() -> None:
    sound = calling(data())
    assert check_callings(content(sound), callings_from_data([entry()])) == ()
    assert check_callings(content(sound), callings_from_data([entry(ring="nope")])) == (
        Problem("callings[0].ring", "unknown_id"),)
    kept = {**sound, "rings": [RING | {"calling_back": False, "threading": "ring_a"}]}
    assert Problem("callings[0].ring", "not_calling_back") in check_callings(content(kept), callings_from_data([entry()]))
    jory = {"ring": "r", "source": "draft", **lettice_data(), "id": "first"}
    assert check_callings(content(sound), callings_from_data([jory])) == (
        Problem("callings[0].items[5].ingredient", "unknown_id"),)
    stocked = {**sound, "ingredients": [*sound["ingredients"], SUNDEW]}
    assert check_callings(content(stocked), callings_from_data([jory])) == ()
    hopeless = entry(layers=1)
    del hopeless["guide"]
    assert check_callings(content(sound), callings_from_data([hopeless])) == (
        Problem("callings.first", "case_fails", ("no_winner",)),)
    assert check_callings(content(sound), {}) == (Problem("visits[0].on_outcome.o_tea.calls", "unknown_id"),)
    undue = put(calling(data()), ("visits", 0, "due_in_days"), GONE)
    assert check_callings(content(undue), callings_from_data([entry()])) == (
        Problem("visits[0].on_outcome.o_tea.calls", "owes_without_due"),)


def test_the_loader_raises_what_the_check_finds(tmp_path: Path) -> None:
    d = calling(data())
    directory = write(d, tmp_path)
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "callings.json").write_text(json.dumps([entry(ring="nope")]))
    with pytest.raises(ContentCheckError) as e:
        load_content(directory, calendar())
    assert Problem("callings[0].ring", "unknown_id") in e.value.problems


def test_a_reply_calling_and_working_is_refused_as_conflicting() -> None:
    d = put(calling(data()), ("visits", 0, "on_outcome", "o_tea", "works"), "r")
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tea", "conflicting_fields")


def test_the_shipped_first_is_a_two_layer_guided_calling_the_solver_passes() -> None:
    lib = shipped()
    c = lib.callings["wat_browband"]
    assert c.ring in {r.id for r in lib.content.rings if r.calling_back}
    assert c.case.layers == 2 and c.case.guide is not None
    assert bottle.check_case(c.case).ok and c.source == "draft"
