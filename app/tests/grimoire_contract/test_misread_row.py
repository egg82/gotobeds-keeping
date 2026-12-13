"""A wrong answer's record names the row it misread (docs/decisions/grimoire.md, "A wrong answer names the misread row"):
the rows the served condition shows the other way from the customer's truth, read from the case's fields."""
from typing import Any

import json
import re
from pathlib import Path

import pytest

from gotobeds_app.api.views.grimoire import grimoire_view
from gotobeds_app.content import cases_from_data, check_grimoire
from gotobeds_app.content.diagnosis import CaseDiagnosis
from gotobeds_app.engine import ContentFormatError, Serve, World, apply, content_from_data
from gotobeds_app.minigames.diagnosis import case_from_data, survivors

from tests.grimoire_contract import build as gb
from tests.visits_contract import build as vb

NAMES = {"c1": "Chill", "c2": "Nerves", "c3": "Damp", "r1": "Rubbed it in.", "r2": "Gave a tonic.", "r3": "Gave a draught."}
WORDS = gb.WORDS


def case(ring: str | None = None) -> dict[str, Any]:
    """c1 stands; c2 shows both rows the other way, c3 only the first (a ring row when `ring` is given)."""
    first: dict[str, Any] = {"id": "f1", "name": "She is yawning", **({"ring": ring} if ring else {})}
    return {"id": "case_a", "features": [first, {"id": "f2", "name": "It is worse at night"}],
            "conditions": [{"id": "c1", "name": "Chill", "ends": "c1", "has": {"f1": "yes", "f2": "either"}},
                           {"id": "c2", "name": "Nerves", "ends": "c2", "has": {"f1": "no", "f2": "no"}},
                           {"id": "c3", "name": "Damp", "ends": "c3", "has": {"f1": "no", "f2": "either"}}],
            "remedies": [{"id": "r1", "name": "r1", "outcome": "cured_a", "did": NAMES["r1"]},
                         {"id": "r2", "name": "r2", "outcome": "worse_a", "did": NAMES["r2"]},
                         {"id": "r3", "name": "r3", "outcome": "slept_a", "did": NAMES["r3"]}],
            "treats": {"c1": ["r1"], "c2": ["r2"], "c3": ["r3"]}, "truth": {"f1": "yes", "f2": "yes"}}


def named(_: str, condition: str, remedy: str) -> tuple[str | None, str | None]:
    return NAMES.get(condition), NAMES.get(remedy)


def lines(serve: tuple[str, str], ring: str | None = None) -> list[str]:
    entry = {**gb.entry("case_d_plain", {"case": "d_plain"}), "about": {"villager": "wilf"}, "text": "asked",
             "went": {"cured_a": "went well", "worse_a": "went badly", "slept_a": "slept"}}
    data = gb.content_data([entry])
    data["grimoire"]["record"] = WORDS
    if ring:
        data["rings"] = [{"id": ring, "name": "Kit's keeping", "subject": "Kit's keeping", "strip": "Kit's keeping", "villager": "wilf", "kept": None, "threading": "k", "due": "02-05",
                          "holders": ["wilf"], "source": "draft"}]
    w = World(vb.calendar(), content_from_data(data), {**vb.cases(), "case_a": CaseDiagnosis(case_from_data(case(ring)))})
    after = apply(vb.to_counter(vb.start(w), w, "d_plain"), Serve("d_plain", *serve), w)
    [page] = [p for p in grimoire_view(after, w, named).customers if p.villager.id == "wilf"]
    [e] = page.entries
    assert e.record is not None
    return e.record.lines


def test_one_misread_row_is_named_straight_after_found() -> None:
    assert lines(("c3", "r3")) == ["Found: Damp", '"She is yawning" was Yes. Damp needs No.', "Gave a draught.", "slept"]


def test_two_misread_rows_are_both_named() -> None:
    assert lines(("c2", "r2")) == ["Found: Nerves", '"She is yawning" was Yes, and "It is worse at night" was Yes. '
                                   "Nerves needs both the other way.", "Gave a tonic.", "went badly"]


def test_a_misread_ring_row_names_its_ring() -> None:
    assert lines(("c3", "r3"), ring="kit")[1] == '"She is yawning" was Yes, and Kit\'s keeping shows it. Damp needs No.'


def test_a_right_answer_names_no_row() -> None:
    assert lines(("c1", "r1")) == ["Found: Chill", "Rubbed it in.", "went well", "What was wrong."]


def test_the_condition_and_rows_come_from_the_case_fields_in_row_order() -> None:
    diagnosis = CaseDiagnosis(case_from_data(case("kit")))
    assert [(m.name, m.ring, m.truth, m.has) for m in diagnosis.misread("c2")] == [
        ("She is yawning", "kit", "yes", "no"), ("It is worse at night", None, "yes", "no")]
    assert diagnosis.misread("c1") == diagnosis.misread("nope") == ()


def test_a_template_must_use_exactly_its_own_fields() -> None:
    for key, bad in (("misread_one", "{row} was {truth}. {condition} needs {has} and {ring}."), ("misread_two", "{row1} was {truth1}."),
                     ("misread_ring", "{row} {truth} {ring} {condition} {has")):
        data = gb.content_data([])
        data["grimoire"]["record"] = {**WORDS, key: bad}
        with pytest.raises(ContentFormatError) as raised:
            content_from_data(data)
        assert raised.value.where == f"grimoire.record.{key}"


def test_a_condition_showing_three_rows_the_other_way_is_refused() -> None:
    three = case()
    three["features"].append({"id": "f3", "name": "It aches"})
    three["truth"]["f3"] = "yes"
    for c in three["conditions"]:
        c["has"]["f3"] = "no" if c["id"] == "c2" else "either"
    three["conditions"][1]["has"]["f2"] = "no"
    data = gb.content_data([{**gb.entry("case_d_plain", {"case": "d_plain"}), "about": {"villager": "wilf"}, "went": {"cured_a": "a"}}])
    data["grimoire"]["record"] = WORDS
    found = check_grimoire(content_from_data(data), {}, {}, diagnoses={"case_a": case_from_data(three)})
    assert [(p.where, p.reason) for p in found if p.reason == "too_many_misread"] == [("cases.case_a.conditions[1]", "too_many_misread")]


def test_yes_and_no_are_written_as_the_table_cells_show_them() -> None:
    table = (Path(__file__).parents[2] / "client/src/diagnosis/draw/table.ts").read_text()
    [(yes, no)] = re.findall(r"SAYS: Record<string, string> = \{ yes: '(\w+)', no: '(\w+)'", table)
    record = json.loads((Path(gb.__file__).parents[2] / "gotobeds_app/content/data/grimoire.json").read_text())["record"]
    assert (record["yes"], record["no"]) == (yes, no)


def test_every_shipped_wrong_answer_names_one_or_two_rows_and_a_right_one_none() -> None:
    cases = cases_from_data(json.loads((Path(gb.__file__).parents[2] / "gotobeds_app/content/data/cases.json").read_text()))
    seen = {0: 0, 1: 0, 2: 0}
    for built in cases.values():
        diagnosis = CaseDiagnosis(built)
        for c in built.conditions:
            rows = diagnosis.misread(c.id)
            standing = c.id in survivors(built, built.truth)
            assert (not rows) == standing and len(rows) <= 2 and all(m.truth != m.has for m in rows), (built.id, c.id)
            seen[len(rows)] += 1
    assert all(seen.values()), seen
