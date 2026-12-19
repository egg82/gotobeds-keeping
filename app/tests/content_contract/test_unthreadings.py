"""`unthreadings.json`: the loader reads each ring's cord and the releasing cases on it when the file is there, refuses
malformed ones at their path, and reports an unknown ring, a case the solver fails from any start the ring's earlier
cases leave, and a reply naming an unknown case or owing a releasing with no due day."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, Problem, load_content
from gotobeds_app.content.unthread_checks import check_unthreadings
from gotobeds_app.content.unthreadings import unthreadings_from_data
from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import GONE, calendar, content, data, lapse_echo, put, write
from tests.minigames.unthread.sample import first_data

RING = {"id": "r", "name": "R", "subject": "R", "strip": "R", "villager": "ann", "kept": None, "threading": "ring_a", "holders": ["ann"], "source": "draft"}
CASE_FIELDS = ("id", "frees", "outcome", "guide")
CARD = {"button": "Let out the day", "title": "The day", "promise": "letting out the day"}


def cord(ring: str = "r") -> dict[str, Any]:
    return {"ring": ring, "charms": first_data()["charms"], "subjects": first_data()["subjects"]}


def entry(**extra: Any) -> dict[str, Any]:
    return {"ring": "r", **{k: v for k, v in first_data().items() if k in CASE_FIELDS}, **extra}


def file(*cases: Any, cords: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"cords": [cord()] if cords is None else cords, "cases": list(cases)}


def with_ring(d: dict[str, Any]) -> dict[str, Any]:
    return {**d, "rings": [RING]}


def releasing(d: dict[str, Any], key: str = "o_tea", case: str = "first") -> dict[str, Any]:
    return put(d, ("visits", 0, "on_outcome", key, "releases"), case)


def later_visit(d: dict[str, Any], case: str) -> dict[str, Any]:
    """`d` with a second visit like the first, on a later day, whose tea reply owes releasing `case`: a later case on
    the ring. (Cases one visit owes through different replies are alternatives, never earlier and later.)"""
    again = json.loads(json.dumps(d["visits"][0])) | {"id": "ann_again"}
    again["on_outcome"] = {"o_tea": {**again["on_outcome"]["o_tea"], "releases": case}}
    later = {"day": 2, "morning": ["ann_again"], "afternoon": [], "night": [], "source": "design"}
    return {**d, "visits": [*d["visits"], again], "days": {**d["days"], "played": [*d["days"]["played"], later]}}


def test_cases_one_visit_owes_through_two_replies_are_each_checked_from_the_same_starts() -> None:
    """Two releasings of the supper owed by one visit's two replies: the visit ends one way, so the second is checked
    from the ring as hung, never from the starts the first leaves (where there would be nothing left to free)."""
    d = releasing(releasing(with_ring(data())), "o_tonic", "twin")
    twin = entry(id="twin", outcome="twin_o")
    del twin["guide"]
    assert check_unthreadings(content(d), unthreadings_from_data(file(entry(), twin))) == ()


def test_the_loader_reads_releasing_cases_only_when_the_file_is_there(tmp_path: Path) -> None:
    assert load_content(write(data(), tmp_path / "none"), calendar()).unthreadings == {}
    d = with_ring(releasing(data()))
    # hung by the visit and only renewed from the wall, so no threading is tied for its released cord to match
    d["rings"] = [{k: v for k, v in RING.items() if k != "threading"} | {"due": "09-29", "gives_way": "If it gives way, the cough is back."}]
    d = lapse_echo(put(d, ("visits", 0, "hangs"), ["r"]))
    directory = write(d, tmp_path / "some")
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "unthreadings.json").write_text(json.dumps(file(entry())))
    lib = load_content(directory, calendar())
    assert list(lib.unthreadings) == ["first"] and lib.unthreadings["first"].ring == "r"
    assert [c.id for c in lib.unthreadings["first"].case.charms] == ["thread", "brass", "grass", "lead", "feather"]
    assert lib.unthreadings["first"].case.hours == 1
    assert set(lib.world().releases) == {"first"}


@pytest.mark.parametrize(("given", "where", "reason"), [
    ([], "unthreadings", "bad_type"),
    ({"cases": []}, "unthreadings.cords", "missing_field"),
    ({**file(), "x": 1}, "unthreadings.x", "unknown_field"),
    (file("not a case"), "unthreadings.cases[0]", "bad_type"),
    (file({k: v for k, v in entry().items() if k != "ring"}), "unthreadings.cases[0].ring", "missing_field"),
    (file(entry(ring="nope")), "unthreadings.cases[0].ring", "unknown_id"),
    (file(entry(hours=1)), "unthreadings.cases[0].hours", "unknown_field"),
    (file(entry(charms=[])), "unthreadings.cases[0].charms", "unknown_field"),
    (file(entry(frees=[])), "unthreadings.cases[0].frees", "too_few"),
    (file(entry(), entry()), "unthreadings.cases[1].id", "duplicate_id"),
    (file(cords=[cord(), cord()]), "unthreadings.cords[1].ring", "duplicate_id"),
    (file(cords=[{**cord(), "hours": 1}]), "unthreadings.cords[0].hours", "unknown_field"),
    (file(entry(card="words")), "unthreadings.cases[0].card", "bad_type"),
    (file(entry(card={"button": "Let it out"})), "unthreadings.cases[0].card.title", "missing_field"),
    (file(entry(card={"button": "Let it out", "title": "The day"})), "unthreadings.cases[0].card.promise", "missing_field"),
    (file(entry(card={**CARD, "title": ""})), "unthreadings.cases[0].card.title", "bad_type"),
    (file(entry(card={**CARD, "line": "x"})), "unthreadings.cases[0].card.line", "unknown_field"),
])
def test_malformed_releasing_cases_are_refused_at_their_path(given: object, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        unthreadings_from_data(given)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_each_problem_is_reported_where_it_is() -> None:
    sound = with_ring(releasing(data()))
    assert check_unthreadings(content(sound), unthreadings_from_data(file(entry()))) == ()
    unknown_ring = unthreadings_from_data(file(entry(ring="nope"), cords=[cord("nope")]))
    assert check_unthreadings(content(sound), unknown_ring) == (Problem("unthreadings.cases[0].ring", "unknown_id"),)
    hopeless = [cord() | {"charms": [c | {"kind": "hold"} if c["id"] == "feather" else c for c in first_data()["charms"]]}]
    unsolvable = unthreadings_from_data(file({k: v for k, v in entry().items() if k != "guide"}, cords=hopeless))
    assert check_unthreadings(content(sound), unsolvable) == (Problem("unthreadings.first", "case_fails", ("no_winner",)),)
    assert check_unthreadings(content(sound), {}) == (Problem("visits[0].on_outcome.o_tea.releases", "unknown_id"),)
    undue = put(with_ring(releasing(data())), ("visits", 0, "due_in_days"), GONE)
    assert check_unthreadings(content(undue), unthreadings_from_data(file(entry()))) == (
        Problem("visits[0].on_outcome.o_tea.releases", "owes_without_due"),)


def test_a_later_case_on_the_ring_is_checked_from_every_start_the_earlier_ones_leave() -> None:
    """The second case comes after the first; from the ring as first hung (the first missed) it solves, but once the
    first freed the supper there is nothing left for it to free."""
    d = later_visit(releasing(with_ring(data())), "again")
    again = entry(id="again", outcome="again_o")
    del again["guide"]
    found = check_unthreadings(content(d), unthreadings_from_data(file(entry(), again)))
    assert found == (Problem("unthreadings.again", "case_fails", ("nothing_to_free", "off=lead", "settled=supper")),)


def test_a_later_case_that_drops_a_subject_an_earlier_one_freed_is_not_cumulative() -> None:
    names = {"id": "t2", "name": "T2", "kind": "name", "names": "day", "rule": "r"}
    charms = first_data()["charms"]
    two = [cord() | {"charms": [*charms[:2], names, *charms[2:]],
                     "subjects": [*first_data()["subjects"], {"id": "day", "name": "the day"}]}]
    d = later_visit(releasing(with_ring(data())), "day_only")
    first_case = {k: v for k, v in entry().items() if k != "guide"}
    later = {**first_case, "id": "day_only", "frees": ["day"], "outcome": "day_o"}
    found = check_unthreadings(content(d), unthreadings_from_data(file(first_case, later, cords=two)))
    assert any(p.where == "unthreadings.day_only" and "not_cumulative" in p.detail for p in found), found


def test_a_releasing_names_what_it_lets_out_exactly_when_it_frees_only_part_of_its_ring() -> None:
    """The same case on a cord holding one more subject frees only part of it: it must carry card words, and the one that
    frees its whole ring must not."""
    sound = content(with_ring(releasing(data())))
    day = {"id": "t2", "name": "T2", "kind": "name", "names": "day", "rule": "r"}
    wider = [cord() | {"charms": [*first_data()["charms"], day], "subjects": [*first_data()["subjects"], {"id": "day", "name": "the day"}]}]
    bare = {k: v for k, v in entry().items() if k != "guide"}

    def card_problems(case: dict[str, Any], cords: list[dict[str, Any]] | None = None) -> list[Problem]:
        return [p for p in check_unthreadings(sound, unthreadings_from_data(file(case, cords=cords))) if p.where.endswith(".card")]

    assert card_problems(bare, wider) == [Problem("unthreadings.first.card", "partial_without_card")]
    assert card_problems(bare | {"card": CARD}, wider) == []
    assert card_problems(bare | {"card": CARD}) == [Problem("unthreadings.first.card", "card_on_whole")]
    assert card_problems(bare) == []


def test_the_loader_raises_what_the_check_finds(tmp_path: Path) -> None:
    d = with_ring(releasing(data()))
    directory = write(d, tmp_path)
    (directory / "rings.json").write_text(json.dumps(d["rings"]))
    (directory / "unthreadings.json").write_text(json.dumps(file(entry(ring="nope"), cords=[cord("nope")])))
    with pytest.raises(ContentCheckError) as e:
        load_content(directory, calendar())
    assert Problem("unthreadings.cases[0].ring", "unknown_id") in e.value.problems


def test_a_reply_releasing_and_working_is_refused_as_conflicting() -> None:
    d = put(with_ring(releasing(data())), ("visits", 0, "on_outcome", "o_tea", "works"), "r")
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tea", "conflicting_fields")
