"""The named player policies (`sim/policies/`): what each aims at is data, its aims come from the run's seed, and a policy's
choices are tested on the shipped content's visits, never by walking a year."""
import json
import logging
import random
from dataclasses import replace
from functools import cache
from pathlib import Path

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import BACK_STEP, FAR_POST, WORKINGS_TO_POST, Command, EndSlot, State, World
from gotobeds_app.engine.counter import order
from gotobeds_app.engine.marsh import figure
from gotobeds_app.services import shipped
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.main import named_pace_failures
from gotobeds_app.sim.branches.placed import LET_GO
from gotobeds_app.sim.branches.routes import load_routes
from gotobeds_app.sim.scenes.held import load_held
from gotobeds_app.sim.policies import Policy, load_policies, variants
from gotobeds_app.sim.policies.aims import policy_aims
from gotobeds_app.sim.policies.runs import ending_day, measure, policy_player
from gotobeds_app.sim.scenes.workings import working_aims
from gotobeds_app.sim.story.pace import HELD_FILE, counted, pace_failures, step_failures, step_scenes, years_failures, years_scenes
from gotobeds_app.sim.violation import EBBA_PACE
from tests.content.customers.story_world import story_library
from tests.guided import unheld
from tests.sim_contract.lib import stood_at_the_step

WORLD = shipped().world()
POLICIES = {p.name: p for p in load_policies()}
AIMS_ONE = POLICIES["aims_one"]
SURE = replace(AIMS_ONE, miss=0.0, neglect=1.0)
"""Aims for one patron as the route floor's routes do: that patron's visits served for the most trust, the rest let go."""


def test_the_policies_are_on_file_with_a_variant_per_ending_row_each_aims_at():
    assert list(POLICIES) == ["aims_one", "aims_two", "careful", "yes_to_everything", "waits_for_the_green", "drifts", "works_hard", "keeps_the_years",
                            "lets_the_wedding_stand", "lets_the_wedding_go", "lets_bryony_down", "works_to_the_seal", "leaves_the_eels", "puts_it_off", "puts_it_off_and_pays_in_herbs",
                            "puts_it_off_but_keeps_the_owed", "ties_the_knots_loose", "takes_the_side_winners",
                            "misreads_the_symptom", "tries_every_answer"]
    assert variants(WORLD, AIMS_ONE) == ("nine_nights", "honest_prices", "something_new", "sent_home")
    assert variants(WORLD, POLICIES["aims_two"]) == ("the_broker", "led_home", "boots_that_fit")
    assert variants(WORLD, POLICIES["careful"]) == ("everyone_else",)
    assert variants(WORLD, POLICIES["drifts"]) == (None,) == variants(WORLD, POLICIES["yes_to_everything"])
    assert variants(WORLD, POLICIES["works_hard"]) == (None,)


def test_the_hard_worker_aims_every_visit_as_its_schedule_does():
    sure = replace(POLICIES["works_hard"], miss=0.0)
    assert dict(policy_aims(WORLD, sure, None, 1)) == working_aims(WORLD)


def test_a_policy_s_own_choices_replace_what_its_schedule_serves_those_visits():
    seal = replace(POLICIES["works_to_the_seal"], miss=0.0)
    assert seal.chooses and all(working_aims(WORLD)[v] != o for v, o in seal.chooses)
    assert dict(policy_aims(WORLD, seal, None, 1)) == {**working_aims(WORLD), **dict(seal.chooses)}


def test_a_policy_without_noise_aims_as_the_route_to_that_ending_does():
    route = next(r for r in load_routes(WORLD) if r.to == "nine_nights")
    aims = dict(policy_aims(WORLD, SURE, "nine_nights", 1))
    assert {b: s for b, s in aims.items() if b in dict(route.aims)} == dict(route.aims)
    kinds = {v.id: v.kind for v in WORLD.content.visits}
    assert all(s == LET_GO[kinds[b]] for b, s in aims.items() if b not in dict(route.aims))  # a regular's visit too


def test_a_missed_aim_is_let_go_and_a_neglected_visit_is_only_let_go_where_the_roll_says():
    aimed = dict(policy_aims(WORLD, SURE, "nine_nights", 1))
    slipped = dict(policy_aims(WORLD, replace(SURE, miss=1.0), "nine_nights", 1))
    kinds = {v.id: v.kind for v in WORLD.content.visits}
    assert slipped.keys() == aimed.keys() and all(slipped[b] == LET_GO[kinds[b]] for b in slipped)
    only = dict(policy_aims(WORLD, replace(SURE, neglect=0.0), "nine_nights", 1))
    assert only and only.keys() < aimed.keys() and all(b.startswith("bryony") for b in only)
    assert policy_aims(WORLD, replace(SURE, neglect=0.0, aims_at=None, serves=None), None, 1) == ()


def test_the_noise_is_the_run_s_seed_and_nothing_else():
    drifts = POLICIES["drifts"]
    assert policy_aims(WORLD, drifts, None, 4) == policy_aims(WORLD, drifts, None, 4)
    assert len({policy_aims(WORLD, drifts, None, s) for s in range(1, 6)}) > 1
    letting = {b for b, _ in policy_aims(WORLD, drifts, None, 4)}
    assert 0 < len(letting) < len([v for v in WORLD.content.visits if v.kind in LET_GO])


def test_the_careful_player_names_only_a_real_problem_met_with_no_keeping_calling_back_or_forgetting_owed():
    careful = replace(POLICIES["careful"], miss=0.0, diagnosis_error=0.0)
    visits = {v.id: v for v in WORLD.content.visits}
    aims = dict(policy_aims(WORLD, careful, "everyone_else", 1))
    served = {b: s for b, s in aims.items() if s not in LET_GO.values()}
    assert served
    for beat, state in served.items():
        reply = visits[beat].on_outcome[state]
        assert reply.meets == "real_problem" and reply.works is None and reply.calls is None and reply.forgets is None
    assert {v.id for v in WORLD.content.visits if v.villager == "bryony" and v.kind in LET_GO} <= aims.keys() | {
        "bryony_keep_gran", "bryony_keep_cottage", "bryony_asks_seventeen"}


def test_the_careful_player_serves_a_plausible_wrong_outcome_at_its_diagnosis_error_rate_and_nowhere_else():
    careful = replace(POLICIES["careful"], miss=0.0)
    assert careful.diagnosis_error == 0.2  # a placeholder until a cold playtest calibrates it
    visits = {v.id: v for v in WORLD.content.visits}
    right = dict(policy_aims(WORLD, replace(careful, diagnosis_error=0.0), "everyone_else", 1))
    wrong = dict(policy_aims(WORLD, replace(careful, diagnosis_error=1.0), "everyone_else", 1))
    assert wrong.keys() == right.keys() and policy_aims(WORLD, careful, "everyone_else", 1) == policy_aims(
        WORLD, careful, "everyone_else", 1)
    diagnoses = {b for b in right if visits[b].kind == "diagnosis" and right[b] not in LET_GO.values()}
    assert diagnoses and all(wrong[b] != right[b] and wrong[b] in visits[b].on_outcome for b in diagnoses)
    assert all(wrong[b] == right[b] for b in right.keys() - diagnoses)  # an ask visit is a choice, never a diagnosis


def test_a_yes_to_everything_player_is_the_promising_one_and_the_others_are_steered():
    assert policy_player(WORLD, POLICIES["yes_to_everything"], None, 1).__name__ == "promising_player"
    assert policy_player(WORLD, AIMS_ONE, "nine_nights", 1).__name__ == "asked"


def test_an_aimed_run_serves_the_aimed_patron_and_plays_clean():
    """A run to day 12 under the noiseless aim at Bryony: her first visit is served, no invariant breaks."""
    lib = shipped()
    run = play(lib, 1, "aims_one:nine_nights", 12, using=policy_player(WORLD, SURE, "nine_nights", 1))
    assert not run.failures
    results = dict(run.state.results)
    assert results["bryony_gran_tired"] not in LET_GO.values()


def test_measure_plays_each_variant_to_the_morning_after_the_ending_day(monkeypatch: pytest.MonkeyPatch):
    days: list[int] = []

    def idle(state: State, library: Library, world: World, rng: random.Random) -> Command:
        return unheld(state, world, EndSlot())

    def fake(lib: object, seed: int, name: str, day: int, **_: object) -> Run:
        days.append(day)
        return play(shipped(), seed, name, 3, using=idle)

    monkeypatch.setattr("gotobeds_app.sim.policies.runs.play", fake)
    found = measure(shipped(), 1, frozenset({"careful", "drifts"}))
    assert [(m.policy.name, m.aim) for m in found] == [("careful", "everyone_else"), ("drifts", None)]
    assert days == [ending_day(WORLD)] * 2 and all(m.reach.runs == 1 for m in found)


@pytest.mark.parametrize("change,message", [
    ({"miss": 1.5}, "not a chance"),
    ({"diagnosis_error": -0.1}, "not a chance"),
    ({"aims_at": "patron"}, "come together"),
    ({"serves": "trust"}, "come together"),
    ({"aims_at": "patron", "serves": "kindly"}, "kindly"),
    ({"aims_at": "patron", "serves": "workings"}, "come together"),
    ({"player": "nobody"}, "no player"),
])
def test_a_policy_file_with_a_bad_field_is_refused(tmp_path: Path, change: dict[str, object], message: str):
    path = tmp_path / "policies.json"
    path.write_text(json.dumps({"policies": [{"name": "p", **change}]}))
    with pytest.raises(ValueError, match=message):
        load_policies(path)


def test_the_only_policy_run_for_light_is_the_careful_one():
    assert [p.name for p in POLICIES.values() if p.light] == ["careful"]
    assert isinstance(AIMS_ONE, Policy)


PACE_DAY = 217
"""The day after the yes-to-every-patron run's walk into the marsh is at its latest; the full run to the ending is the sweep's."""
EARLY_STEP_DAY = 30
"""With every threshold at one working, the yes run has her at the back step, her line played, by here."""
YEARS_DAY = 80
"""By here the run that lets Bryony down has brought the remarks on the years it can (the first on day 37): they are judged from a run this short.
It spends years before Gran's funeral, so Bryony's Gran-gone-first remark is the run that waits for the green's (`test_holding.py`)."""
ROUTE_DAY = 190
"""After the last of the routes has reached the back step (day 185, on the story's customers)."""
YES = POLICIES["yes_to_everything"]
GRAN_GONE_UNMET = "bryony_grey_hair_gran_gone did not come with the years spent in its band"


def test_the_thresholds_name_every_post_from_the_one_below_the_far_post_to_the_back_step_in_order():
    assert len(WORKINGS_TO_POST) == FAR_POST - BACK_STEP
    assert all(a < b for a, b in zip(WORKINGS_TO_POST, WORKINGS_TO_POST[1:]))


def test_saying_yes_to_every_patron_brings_ebba_to_the_back_step_on_the_last_threshold_and_her_line_there_plays():
    [run], found = pace_failures(shipped(), (YES,), PACE_DAY, seeds=1)
    assert counted(run) >= WORKINGS_TO_POST[-1] and any(b == "ebba_at_step" for b, _ in run.state.results)
    assert {f.violation.detail for f in found} == {"no policy leaves her partway"}


def test_a_back_step_the_yes_policy_cannot_reach_turns_the_pace_check_red(monkeypatch: pytest.MonkeyPatch):
    def yes_pace_failures(last: int) -> list[str]:
        monkeypatch.setattr(figure, "WORKINGS_TO_POST", (*(1,) * (len(WORKINGS_TO_POST) - 1), last))
        _, found = pace_failures(shipped(), (YES,), EARLY_STEP_DAY, seeds=1)
        return [f.violation.invariant for f in found if f.player == YES.name]

    assert yes_pace_failures(1) == []
    assert yes_pace_failures(100) == [EBBA_PACE]


def test_a_back_step_whose_line_never_plays_turns_the_pace_check_red(monkeypatch: pytest.MonkeyPatch):
    def never(state: State, world: World, day: int) -> tuple[str, ...]:
        return ()

    monkeypatch.setattr(order, "at_dawn", never)
    monkeypatch.setattr(order, "at_step", never)
    _, found = pace_failures(shipped(), (YES,), PACE_DAY, seeds=1)
    [bad] = [f for f in found if f.player == YES.name]
    assert bad.violation.invariant == EBBA_PACE and "never played" in bad.violation.detail


def test_a_one_patron_way_that_reaches_the_back_step_turns_the_pace_check_red(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(figure, "WORKINGS_TO_POST", (1,) * len(WORKINGS_TO_POST))
    _, found = pace_failures(shipped(), (AIMS_ONE,), 60, seeds=1)
    assert [f.player for f in found if f.violation.invariant == EBBA_PACE and "partway" in f.violation.detail] == [
        f"aims_one:{aim}" for aim in variants(WORLD, AIMS_ONE)]


def test_a_policy_that_should_stay_partway_turns_the_pace_check_red_when_it_reaches_the_back_step():
    _, found = pace_failures(shipped(), (replace(YES, ebba="partway"),), PACE_DAY, seeds=1)
    assert [f.violation.invariant for f in found if f.player == YES.name] == [EBBA_PACE]


def test_a_scene_on_the_back_step_no_run_plays_fails_unless_it_is_held_and_a_held_one_that_plays_fails():
    scenes = step_scenes(WORLD)
    assert {"ebba_at_step", "ebba_post_0", "bryony_comes_by_front", "amos_comes_by_front"} <= set(scenes)
    held = {"bryony_comes_by_front": 405}
    runs = (stood_at_the_step(tuple(s for s in scenes if s not in held)),)
    assert step_failures(WORLD, runs, held) == ()
    assert {f.violation.detail.split()[0] for f in step_failures(WORLD, runs, {})} >= {"bryony_comes_by_front"}
    came = step_failures(WORLD, runs, {**held, "ebba_post_0": 405})
    assert [f.violation.detail for f in came] == ["ebba_post_0 is held under #405 and came"]


def test_each_scene_on_the_years_but_gran_gone_first_comes_in_the_run_that_lets_bryony_down_and_a_removed_riding_entry_turns_it_red():
    runs, _ = pace_failures(shipped(), (POLICIES["lets_bryony_down"],), YEARS_DAY, seeds=1)
    assert {"bryony_grey_hair", "hob_looks_old", "wilf_gone_old"} <= set(years_scenes(WORLD)), "control: the three remarks are looked at"
    assert [f.violation.detail for f in years_failures(WORLD, runs)] == [GRAN_GONE_UNMET]
    lib = shipped()
    days = lib.content.days
    cut = replace(lib, content=replace(lib.content, days=replace(days, riding=tuple(r for r in days.riding if r.scene != "wilf_gone_old"))))
    found = years_failures(cut.world(), pace_failures(cut, (POLICIES["lets_bryony_down"],), YEARS_DAY, seeds=1)[0])
    assert [f.violation.detail for f in found] == [GRAN_GONE_UNMET, "wilf_gone_old did not come with the years spent in its band"]


def test_every_counted_pace_and_step_failure_is_logged_with_its_seed_and_player(caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    assert named_pace_failures(WORLD, (), ()) == [] and not caplog.records  # control: nothing counted, nothing logged
    planted = replace(YES, ebba="partway")
    runs, pace = pace_failures(shipped(), (planted,), PACE_DAY, seeds=1)
    counted_failures = named_pace_failures(WORLD, runs, pace)
    lines = [dict(getattr(r, "fields", {})) for r in caplog.records if r.getMessage() == "sim.violation"]
    assert counted_failures and len(lines) == len(counted_failures)
    assert {(line["seed"], line["player"], line["invariant"]) for line in lines} >= {(f.seed, f.player, EBBA_PACE) for f in pace}


ROUTES = {"amos_comes_by_front": "keeps_the_years", "bryony_comes_by_front": "lets_bryony_down"}


@cache
def routed(route: str) -> Run:
    # The routes are the story's: without the ordinary customers each year plays in about half the steps.
    [run], found = pace_failures(story_library(shipped()), (POLICIES[route],), None, seeds=1)
    assert {f.violation.detail for f in found} == {"no policy leaves her partway"}
    return run


@pytest.mark.parametrize("scene,route", ROUTES.items())
def test_each_front_door_scene_comes_in_its_own_route(scene: str, route: str):
    assert scene in {b for b, _ in routed(route).state.results}


def test_no_scene_waiting_on_the_back_step_is_held_and_a_run_that_brought_each_is_clean():
    assert load_held(HELD_FILE) == {}
    assert step_failures(WORLD, (stood_at_the_step(step_scenes(WORLD)),)) == ()


@pytest.mark.parametrize("route", ROUTES.values())
def test_a_route_whose_scene_does_not_come_turns_the_pace_check_red(route: str):
    wrong = replace(POLICIES[route], scene="hob_milk_sours")
    _, found = pace_failures(story_library(shipped()), (wrong,), ROUTE_DAY, seeds=1)
    assert [f.violation.detail for f in found if f.player == route] == [
        f"{route} reached the back step and hob_milk_sours never came"]


def test_each_route_names_the_scene_it_brings():
    assert {p.scene: p.name for p in POLICIES.values() if p.scene} == ROUTES


def test_the_keeping_route_plays_the_years_and_never_walks():
    run = routed("keeps_the_years")
    assert run.state.workings and not any(kind == "walk" for _, kind in run.state.workings)


def test_the_letting_down_route_lets_bryony_go_to_the_forgetting():
    run = routed("lets_bryony_down")
    assert dict(run.state.trust)["bryony"] < 0 and any(kind == "forgetting" for _, kind in run.state.workings)
