"""A case's record on its villager's page (docs/decisions/grimoire.md, "A case is recorded on its villager's page"): an
entry `learned` `{"case": visit}`, written once when the visit has a result, and the record the view builds from it."""
from typing import Any

import pytest

from gotobeds_app.api.views.grimoire import grimoire_view
from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import Concluded, ContentFormatError, EndSlot, HandOver, Serve, State, World, apply, content_from_data
from gotobeds_app.minigames.diagnosis import case_from_data

from tests.grimoire_contract import build as gb
from tests.visits_contract import build as vb

NAMES = {"c1": "Chill", "c2": "Nerves", "r1": "Rubbed it in.", "r2": "Gave a tonic."}
WORDS = {"found": "Found:", "real_trouble": "What was wrong.", "not_seen_to": "Not seen to."}


def named(case: str, condition: str, remedy: str) -> tuple[str | None, str | None]:
    return NAMES.get(condition), NAMES.get(remedy)


def data(*entries: dict[str, Any], words: bool = True) -> dict[str, Any]:
    d = gb.content_data(list(entries))
    if words:
        d["grimoire"]["record"] = WORDS
    return d


def world(*entries: dict[str, Any]) -> World:
    return World(vb.calendar(), content_from_data(data(*entries)), vb.cases())


def record(visit: str, went: Any = None, **change: Any) -> dict[str, Any]:
    e = {**gb.entry(f"case_{visit}", {"case": visit}), "about": {"villager": "wilf"}, "text": f"asked at {visit}",
         "went": went if went is not None else {"cured_a": "went well"}}
    return {**e, **change}


def records(w: World, state: State) -> list[tuple[str, Any]]:
    [page] = [p for p in grimoire_view(state, w, named).customers if p.villager.id == "wilf"]
    return [(e.text, e.record and e.record.model_dump()) for e in page.entries]


def test_the_format_reads_a_case_learned_and_how_each_outcome_went() -> None:
    [e] = world(record("d_owe", {"cured_a": "handed over", "worse_a": "worse"})).content.grimoire.entries
    assert (e.learned, e.went) == (Concluded("d_owe"), (("cured_a", "handed over"), ("worse_a", "worse")))
    for bad in ({}, {"cured_a": ""}, ["cured_a"]):
        with pytest.raises(ContentFormatError):
            world(record("d_owe", bad))


def test_a_record_is_written_once_dated_by_the_command_that_concludes_its_visit() -> None:
    w = world(record("d_plain"))
    before = vb.to_counter(vb.start(w), w, "d_plain")
    after = apply(before, Serve("d_plain", "c1", "r1"), w)
    assert after.diagnosed == (("d_plain", "c1", "r1"),)
    assert after.learned == (("case_d_plain", before.day),)
    assert records(w, after) == [("asked at d_plain", {"lines": ["Found: Chill", "Rubbed it in.", "went well", "What was wrong."]})]


def test_an_owed_visit_is_recorded_at_the_hand_over_not_the_serve() -> None:
    w = world(record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))
    owed = vb.owing(vb.to_counter(vb.start(w), w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    assert "case_d_owe" not in [x for x, _ in owed.learned]
    handed = apply(owed, HandOver("d_owe"), w)
    assert records(w, handed) == [("asked at d_owe", {"lines": ["Found: Chill", "Rubbed it in.", "handed over", "What was wrong."]})]


def test_the_record_names_what_was_named_and_given_even_when_it_was_wrong() -> None:
    w = world(record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))
    worse = apply(vb.to_counter(vb.start(w), w, "d_owe"), Serve("d_owe", "c1", "r2"), w)
    [(_, rec)] = records(w, worse)
    assert rec == {"lines": ["Found: Chill", "Gave a tonic.", "worse", "What was wrong."]}


def test_a_lapsed_case_and_lapsed_owed_work_say_not_seen_to_and_nothing_more() -> None:
    w = world(record("d_plain"), record("d_owe", {"cured_a": "handed over", "worse_a": "worse"}))
    state = vb.owing(vb.to_counter(vb.start(w), w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    while len(state.learned) < 2:
        state = apply(state, EndSlot(), w)
    nothing = {"lines": ["Not seen to."]}
    assert sorted(records(w, state)) == [("asked at d_owe", nothing), ("asked at d_plain", nothing)]


def test_an_entry_learned_any_other_way_has_no_record() -> None:
    w = world(record("d_plain"), {**gb.entry("plain", {"beat": "d_plain", "is": ["cured_a"]}), "about": {"villager": "wilf"}})
    after = apply(vb.to_counter(vb.start(w), w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    assert [(t, r is None) for t, r in records(w, after)] == [("asked at d_plain", False), ("plain", True)]


def case(did: tuple[str | None, ...] = ("Rubbed it in.", "Gave a tonic.")) -> dict[str, Any]:
    remedies = [{"id": f"r{i + 1}", "name": f"r{i + 1}", "outcome": f"o{i + 1}", **({"did": d} if d else {})}
                for i, d in enumerate(did)]
    return {"id": "case_a", "features": [{"id": "f", "name": "f"}],
            "conditions": [{"id": c, "name": c, "ends": c, "has": {"f": "either"}} for c in ("c1", "c2")],
            "remedies": remedies, "treats": {"c1": ["r1"], "c2": []}, "truth": {"f": "yes"}}


def problems(*entries: dict[str, Any], words: bool = True, did: tuple[str | None, ...] = ("a.", "b.")) -> list[tuple[str, str]]:
    found = check_grimoire(content_from_data(data(*entries, words=words)), {}, {}, diagnoses={"case_a": case_from_data(case(did))})
    return [(p.where, p.reason) for p in found]


def _all(**change: Any) -> list[dict[str, Any]]:
    """A sound record for every diagnosis visit of the make contract's content, with `change` on d_plain's."""
    wents = {"d_owe": {"cured_a": "a", "worse_a": "b"}, "d_undiag": {"cured_a": "a", "slept_a": "b"}}
    return [{**record(v, wents.get(v)), **(change if v == "d_plain" else {})}
            for v in ("d_plain", "d_owe", "d_owe_b", "d_nodue", "d_undiag")]


def test_sound_records_for_every_diagnosis_visit_have_no_problems() -> None:
    assert problems(*_all()) == []


def test_once_there_is_a_record_every_diagnosis_visit_needs_one_and_only_one() -> None:
    assert problems(record("d_plain")) == [("visits[3]", "missing_record"), ("visits[4]", "missing_record"),
                                           ("visits[5]", "missing_record"), ("visits[6]", "missing_record")]
    assert problems(*_all(), record("d_plain", id="again")) == [("grimoire.entries[5].learned.case", "duplicate_record")]


def test_a_record_is_the_shopkeepers_fact_on_its_visits_villagers_page() -> None:
    assert problems(*_all(about={"ingredient": "salt"}, hand="ebba", kind="guess")) == [
        ("grimoire.entries[0].about", "wrong_page"), ("grimoire.entries[0].hand", "bad_value")]
    assert problems(*_all(kind="gap")) == [("grimoire.entries[0].kind", "bad_value")]


def test_a_record_names_a_diagnosis_visit_and_says_how_each_of_its_outcomes_went() -> None:
    assert problems(*_all(learned={"case": "ghost"}))[0] == ("grimoire.entries[0].learned.case", "unknown_id")
    assert problems(*_all(learned={"case": "t_a"}))[0] == ("grimoire.entries[0].learned.case", "not_diagnosis")
    assert problems(*_all(went={"worse_a": "x"})) == [("grimoire.entries[0].went", "missing_outcome"),
                                                       ("grimoire.entries[0].went.worse_a", "unknown_outcome")]


def test_records_need_their_shared_words_and_a_phrase_for_every_answer_of_their_case() -> None:
    assert problems(*_all(), words=False) == [("grimoire.record", "missing_field")]
    assert problems(*_all(), did=("a.", None, "c.", None)) == [("cases.case_a.remedies[1]", "missing_phrase"),
                                                              ("cases.case_a.remedies[3]", "missing_phrase")]
    assert problems(gb.entry("x"), words=False, did=(None,)) == [], "no record: neither is needed"


def test_went_belongs_only_on_a_record() -> None:
    assert problems(*_all(), {**gb.entry("x"), "went": {"cured_a": "a"}}) == [("grimoire.entries[5].went", "went_without_case")]
