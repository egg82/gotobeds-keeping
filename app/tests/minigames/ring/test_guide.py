"""The guided First: each way a script can be unsound."""
from collections.abc import Callable
from typing import Any

from gotobeds_app.minigames.ring import case_from_data, check_guide
from tests.minigames.ring.sample import small_data


def failures(edit: Callable[[list[Any]], object]) -> tuple[str, ...]:
    data = small_data()
    edit(data["guide"]["steps"])
    case = case_from_data(data)
    assert case.guide is not None
    return check_guide(case, case.guide)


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
