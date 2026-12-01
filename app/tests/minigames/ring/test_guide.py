"""The guided First: one allowed action per step, the step a plan is on, and each way a script can be unsound."""
from collections.abc import Callable
from typing import Any

from gotobeds_app.minigames.ring import Commit, Place, Plan, allowed, case_from_data, check_guide, current_step, place, start
from tests.minigames.ring.sample import small, small_data


def test_each_step_allows_only_its_own_action() -> None:
    case = small()
    assert case.guide is not None
    plan = start(case)
    for step in case.guide.steps[:-1]:
        assert current_step(case.guide, plan) == step
        assert allowed(case.guide, plan, step.act)
        assert not allowed(case.guide, plan, Commit())
        assert isinstance(step.act, Place)
        assert not allowed(case.guide, plan, Place(step.act.charm, (step.act.at + 1) % case.places))
        plan = place(case, plan, step.act.charm, step.act.at)
    assert current_step(case.guide, plan) == case.guide.steps[-1]
    assert allowed(case.guide, plan, Commit())
    assert not allowed(case.guide, plan, Place("feather", 0))


def test_a_plan_off_the_script_is_on_the_first_step_it_does_not_show() -> None:
    case = small()
    assert case.guide is not None
    assert current_step(case.guide, Plan(("feather", "bit", None))) == case.guide.steps[0]
    assert current_step(case.guide, Plan(("tooth", None, "grass"))) == case.guide.steps[1]


def failures(edit: Callable[[list[Any]], object]) -> tuple[str, ...]:
    data = small_data()
    edit(data["guide"]["steps"])
    case = case_from_data(data)
    assert case.guide is not None
    return check_guide(case, case.guide)


def test_the_sample_guide_is_sound() -> None:
    assert failures(lambda steps: None) == ()


def test_a_commit_before_the_end_or_none_at_the_end_is_refused() -> None:
    assert failures(lambda steps: steps.insert(1, {"act": {"kind": "commit"}, "lights": [], "do": "d", "why": "w"})) == ("guide_commit_not_last",)
    assert failures(lambda steps: steps.pop()) == ("guide_commit_not_last",)


def test_a_step_the_rules_refuse_fails() -> None:
    def clash(steps: list[Any]) -> None:
        steps[1]["act"]["at"] = 0
    assert failures(clash) == ("guide_refused",)


def test_a_script_that_leaves_a_place_empty_fails() -> None:
    assert failures(lambda steps: steps.pop(2)) == ("guide_incomplete",)


def test_a_script_whose_ring_does_not_hold_fails() -> None:
    def feather(steps: list[Any]) -> None:
        steps[2]["act"]["charm"] = "feather"
    assert failures(feather) == ("guide_slack",)
