"""The named player policies (`sim/policies/`): what each aims at is data, its aims come from the run's seed, and a policy's
choices are tested on the shipped content's visits, never by walking a year."""
import random
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import WORKINGS_TO_POST, Command, EndSlot, State, World
from gotobeds_app.engine.counter import order
from gotobeds_app.engine.marsh import figure
from gotobeds_app.services import shipped
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.placed import LET_GO
from gotobeds_app.sim.scenes.held import load_held
from gotobeds_app.sim.policies import load_policies, variants
from gotobeds_app.sim.policies.aims import policy_aims
from gotobeds_app.sim.policies.runs import ending_day, measure
from gotobeds_app.sim.scenes.workings import working_aims
from gotobeds_app.sim.story.pace import HELD_FILE, counted, pace_failures, step_failures, step_scenes, years_failures, years_scenes
from gotobeds_app.sim.violation import EBBA_PACE
from tests.content.customers.story_world import story_library
from tests.guided import unheld
from tests.sim_contract.lib import stood_at_the_step

WORLD = shipped().world()
POLICIES = {p.name: p for p in load_policies()}
AIMS_ONE = POLICIES["aims_one"]
def test_a_policy_s_own_choices_replace_what_its_schedule_serves_those_visits():
    seal = replace(POLICIES["works_to_the_seal"], miss=0.0)
    assert seal.chooses and all(working_aims(WORLD)[v] != o for v, o in seal.chooses)
    assert dict(policy_aims(WORLD, seal, None, 1)) == {**working_aims(WORLD), **dict(seal.chooses)}


def test_the_noise_is_the_run_s_seed_and_nothing_else():
    drifts = POLICIES["drifts"]
    assert policy_aims(WORLD, drifts, None, 4) == policy_aims(WORLD, drifts, None, 4)
    assert len({policy_aims(WORLD, drifts, None, s) for s in range(1, 6)}) > 1
    letting = {b for b, _ in policy_aims(WORLD, drifts, None, 4)}
    assert 0 < len(letting) < len([v for v in WORLD.content.visits if v.kind in LET_GO])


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


PACE_DAY = 217
"""The day after the yes-to-every-patron run's walk into the marsh is at its latest; the full run to the ending is the sweep's."""
EARLY_STEP_DAY = 30
"""With every threshold at one working, the yes run has her at the back step, her line played, by here."""
YEARS_DAY = 80
"""By here the run that lets Bryony down has brought the remarks on the years it can (the first on day 37): they are judged from a run this short.
It spends years before Gran's funeral, so Bryony's Gran-gone-first remark is the run that waits for the green's."""
ROUTE_DAY = 190
"""After the last of the routes has reached the back step (day 185, on the story's customers)."""
YES = POLICIES["yes_to_everything"]
GRAN_GONE_UNMET = "bryony_grey_hair_gran_gone did not come with the years spent in its band"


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
