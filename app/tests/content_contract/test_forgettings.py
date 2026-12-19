"""`workings/forgettings.json`: the loader reads the forgetting cases when the file is there, refuses malformed ones at their path,
and reports a case the solver fails and a reply naming an unknown case or owing a forgetting with no due day. The
shipped file holds Lettice's guided First, placed for the visit that asks her to forget her brother."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from gotobeds_app.content import ContentCheckError, Problem, load_content
from gotobeds_app.content.forgettings import check_forgettings, forgettings_from_data
from gotobeds_app.content.forgettings.shapes import answers, twins
from gotobeds_app.engine import ContentFormatError
from gotobeds_app.minigames import forget
from tests.content_contract.build import GONE, calendar, content, data, lapse_echo, put, write
from tests.minigames.forget.sample import first_data, herb
from tests.sim_contract.lib import library


def forgetting(d: dict[str, object], key: str = "o_tea", case: str = "first") -> dict[str, object]:
    return put(d, ("visits", 0, "on_outcome", key, "forgets"), case)


def test_the_loader_reads_forgetting_cases_only_when_the_file_is_there(tmp_path: Path) -> None:
    assert load_content(write(data(), tmp_path / "none"), calendar()).forgettings == {}
    balm = {"id": "balm", "inputs": {"mint": 1}, "hours": [1], "makes": "balm", "known_from": {"day": 1, "slot": "morning"},
            "source": "draft"}
    directory = write(lapse_echo(put(forgetting(data()), ("recipes",), [balm])), tmp_path / "some")
    (directory / "workings").mkdir()
    (directory / "workings" / "forgettings.json").write_text(json.dumps([first_data()]))
    lib = load_content(directory, calendar())
    assert list(lib.forgettings) == ["first"] and lib.world().forgettings["first"].fewest == 1


@pytest.mark.parametrize(("given", "where", "reason"), [
    ({}, "forgettings", "bad_type"),
    (["not a case"], "forgettings[0]", "bad_type"),
    ([{**first_data(), "x": 1}], "forgettings[0].x", "unknown_field"),
    ([first_data(), first_data()], "forgettings[1].id", "duplicate_id"),
])
def test_malformed_forgetting_cases_are_refused_at_their_path(given: object, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        forgettings_from_data(given)
    assert (e.value.where, e.value.reason) == (where, reason)


def test_each_problem_is_reported_where_it_is() -> None:
    sound = forgetting(data())
    assert check_forgettings(content(sound), forgettings_from_data([first_data()])) == ()
    assert check_forgettings(content(sound), {}) == (Problem("visits[0].on_outcome.o_tea.forgets", "unknown_id"),)
    undue = put(forgetting(data()), ("visits", 0, "due_in_days"), GONE)
    assert check_forgettings(content(undue), forgettings_from_data([first_data()])) == (
        Problem("visits[0].on_outcome.o_tea.forgets", "owes_without_due"),)


def test_a_case_the_solver_fails_is_reported() -> None:
    easy = {"id": "easy", "herbs": [herb("a", "reed", 0), herb("b", "reed", 1)],
            "ties": [{"id": "ab", "herbs": ["a", "b"]}], "burn": ["a"], "spare": [], "outcomes": {"done": "o"}}
    assert check_forgettings(content(data()), forgettings_from_data([easy])) == (
        Problem("forgettings.easy", "case_fails", ("shortcut_guess",)),)


def test_a_case_whose_thread_crosses_a_card_is_refused_at_load(tmp_path: Path) -> None:
    crossed = first_data()
    for herb_id, x in (("door", 18), ("wed", 50), ("son", 82)):
        next(h for h in crossed["herbs"] if h["id"] == herb_id)["at"] = {"x": x, "y": 4}
    problems = check_forgettings(content(data()), forgettings_from_data([crossed]))
    assert [(p.where, p.reason) for p in problems] == [("forgettings.first", "thread_crosses_card")]
    assert {"phone:door_son:wed", "desktop:door_son:wed"} <= set(problems[0].detail)
    directory = write(forgetting(data()), tmp_path)
    (directory / "workings").mkdir()
    (directory / "workings" / "forgettings.json").write_text(json.dumps([crossed]))
    with pytest.raises(ContentCheckError) as e:
        load_content(directory, calendar())
    assert any(p.reason == "thread_crosses_card" for p in e.value.problems)


def test_the_loader_raises_what_the_check_finds(tmp_path: Path) -> None:
    directory = write(forgetting(data(), case="nope"), tmp_path)
    (directory / "workings").mkdir()
    (directory / "workings" / "forgettings.json").write_text(json.dumps([first_data()]))
    with pytest.raises(ContentCheckError) as e:
        load_content(directory, calendar())
    assert Problem("visits[0].on_outcome.o_tea.forgets", "unknown_id") in e.value.problems


def test_a_herb_spends_only_an_ingredient_the_herb_bed_grows() -> None:
    def bound(ingredient: str) -> dict[str, object]:
        herbs = [herb("wed", "moss", 0), herb("door", "reed", 1, ingredient=ingredient), herb("son", "myrtle", 2, catches_from="door")]
        return {**first_data(), "herbs": herbs}
    sound = forgetting(data())
    assert check_forgettings(content(sound), forgettings_from_data([bound("fern")])) == ()
    assert check_forgettings(content(sound), forgettings_from_data([bound("mint")])) == (
        Problem("forgettings.first.herbs[1].ingredient", "not_herb_bed"),)
    assert check_forgettings(content(sound), forgettings_from_data([bound("nettle")])) == (
        Problem("forgettings.first.herbs[1].ingredient", "unknown_id"),)


def test_the_shipped_bundles_spend_the_herb_bed_plants_they_hold() -> None:
    spent = {k: {h.id: h.ingredient for h in c.herbs if h.ingredient is not None} for k, c in library().forgettings.items()}
    assert spent["wilf_sickroom"] == {"sage": "sage"}
    assert spent["amos_sickroom"] == {"sage": "sage", "angelica": "angelica", "myrtle": "bog_myrtle"}
    assert spent["ivy_sickroom"] == {"sage": "sage", "myrtle": "bog_myrtle", "green": "bog_myrtle"}
    assert spent["lettice_brother"] == {"door": "sage", "son": "bog_myrtle"}
    kinds = {h.kind for c in library().forgettings.values() for h in c.herbs if h.ingredient is not None}
    assert kinds == {"reed", "myrtle"}, "reed-kind sage and angelica spend too; only the bed's plants are named"


def test_a_reply_forgetting_and_releasing_is_refused_as_conflicting() -> None:
    d = put(forgetting(data()), ("visits", 0, "on_outcome", "o_tea", "releases"), "x")
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tea", "conflicting_fields")


def test_the_shipped_first_is_lettices_guided_bundle_costing_one_memory() -> None:
    case = library().forgettings["lettice_brother"]
    assert case.guide is not None and forget.fewest_memories(case) == 1
    assert forget.check_case(case).ok
    assert all(h.memory is not None for h in case.herbs)


def test_two_smokes_with_one_answer_shape_are_twins() -> None:
    smokes = {k: c for k, c in library().forgettings.items() if c.smoke}
    assert sorted(smokes) == ["amos_sickroom", "bells_sickroom", "ivy_sickroom", "wilf_sickroom"]
    assert list(twins(smokes)) == []
    assert answers(smokes["wilf_sickroom"]), "the control: a smoke has winning shapes to compare"
    planted = {**smokes, "wilf_again": replace(smokes["wilf_sickroom"], id="wilf_again")}
    assert [(a, b) for a, b, _ in twins(planted)] == [("wilf_again", "wilf_sickroom")]
    problems = check_forgettings(content(data()), planted)
    assert [(p.where, p.reason) for p in problems if p.reason == "smoke_twin"] == [("forgettings.wilf_again", "smoke_twin")]


def test_every_catches_from_has_a_source_that_passes_fire_to_it() -> None:
    shipped = library().forgettings
    assert sum(h.catches_from is not None for c in shipped.values() for h in c.herbs) > 10, "the control: there are myrtles to check"
    problems = check_forgettings(content(data()), shipped)
    assert [p for p in problems if p.reason == "catches_unsourced"] == []
    assert {c.id for c in shipped.values() if forget.unsourced(c)} == set()


def test_a_myrtle_catching_from_a_herb_that_does_not_pass_to_it_is_refused() -> None:
    ivy = library().forgettings["ivy_sickroom"]
    planted = replace(ivy, herbs=tuple(replace(h, catches_from="myrtle") if h.id == "green" else h for h in ivy.herbs))
    assert forget.unsourced(planted) == ("green",)
    problems = check_forgettings(content(data()), {**library().forgettings, "ivy_sickroom": planted})
    assert [(p.where, p.reason) for p in problems if p.reason == "catches_unsourced"] == [
        ("forgettings.ivy_sickroom.herbs[3].catches_from", "catches_unsourced")]


def test_ivy_s_sickroom_has_four_winning_plans_all_lit_at_the_myrtle() -> None:
    ivy = library().forgettings["ivy_sickroom"]
    assert len(forget.plans(ivy)) == 80
    assert {(p.light, p.wet, p.cut) for p in forget.winners(ivy)} == {
        ("myrtle", wet, cut) for wet in (None, "green") for cut in (None, "myrtle_green")}
    assert len(forget.winners(ivy)) == 4
