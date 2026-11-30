"""The rules: marks rule conditions out, the reading is live, a commit pays and gives."""
import dataclasses
from typing import Any, cast

import pytest
from collections.abc import Callable

from gotobeds_app.minigames.diagnosis import (
    Case, Outcome, Plan, Refused, case_from_data, commit, pencil, pick_condition, pick_remedy, reading, survivors,
)
from tests.minigames.diagnosis.sample import base, base_data


def marked(**marks: str) -> Plan:
    plan = Plan()
    for feature, mark in marks.items():
        plan = pencil(base(), plan, feature, mark)
    return plan


def test_an_empty_plan_rules_nothing_out() -> None:
    r = reading(base(), Plan())
    assert r.surviving == ("X", "Y", "Z", "W") and dict(r.ruled_out) == {}


def test_a_mark_rules_out_every_condition_that_disagrees_and_names_the_feature() -> None:
    r = reading(base(), marked(b="no"))
    assert dict(r.ruled_out) == {"Y": ("b",), "W": ("b",)}
    assert r.surviving == ("X", "Z")


def test_ruled_out_lists_every_clash_in_feature_order() -> None:
    r = reading(base(), marked(d="no", a="no", b="yes"))
    assert r.ruled_out["X"] == ("a", "b")


def test_either_never_clashes() -> None:
    for mark in ("yes", "no"):
        assert "X" not in reading(base(), marked(c=mark)).ruled_out


def test_an_unmarked_feature_rules_nothing_out() -> None:
    r = reading(base(), marked(a="yes"))
    assert dict(r.ruled_out) == {"Z": ("a",), "W": ("a",)}
    assert r.surviving == ("X", "Y")


def test_the_true_marks_leave_only_the_true_condition() -> None:
    case = base()
    assert survivors(case, case.truth) == ("X",)


def test_a_false_mark_can_rule_out_the_true_condition_and_it_can_still_be_committed() -> None:
    case = base()
    plan = pick_remedy(case, pick_condition(case, marked(a="no"), "X"), "r1")
    assert "X" in reading(case, plan).ruled_out
    assert commit(case, plan).kind == "cured"


def test_pencilling_returns_a_new_plan_and_leaves_the_old_one() -> None:
    case, before = base(), Plan()
    after = pencil(case, before, "a", "yes")
    assert dict(before.marks) == {} and dict(after.marks) == {"a": "yes"}


def test_remarking_replaces_and_none_clears() -> None:
    case = base()
    plan = pencil(case, pencil(case, Plan(), "a", "yes"), "a", "no")
    assert dict(plan.marks) == {"a": "no"}
    assert dict(pencil(case, plan, "a", None).marks) == {}
    assert dict(pencil(case, Plan(), "a", None).marks) == {}


def test_steps_keep_the_rest_of_the_plan() -> None:
    case = base()
    plan = pick_remedy(case, pick_condition(case, pencil(case, Plan(), "a", "yes"), "X"), "r1")
    assert (dict(plan.marks), plan.condition, plan.remedy) == ({"a": "yes"}, "X", "r1")
    cleared = pick_condition(case, pick_remedy(case, plan, None), None)
    assert (cleared.condition, cleared.remedy, dict(cleared.marks)) == (None, None, {"a": "yes"})


REFUSALS: list[tuple[Callable[[Case], object], str]] = [
    (lambda c: pencil(c, Plan(), "zz", "yes"), "unknown_feature"),
    (lambda c: pencil(c, Plan(), "a", "maybe"), "bad_mark"),
    (lambda c: pencil(c, Plan(), "a", "either"), "bad_mark"),
    (lambda c: pick_condition(c, Plan(), "nope"), "unknown_condition"),
    (lambda c: pick_remedy(c, Plan(), "nope"), "unknown_remedy"),
    (lambda c: commit(c, Plan()), "incomplete_plan"),
    (lambda c: commit(c, pick_condition(c, Plan(), "X")), "incomplete_plan"),
    (lambda c: commit(c, pick_remedy(c, Plan(), "r1")), "incomplete_plan"),
]


@pytest.mark.parametrize("step,reason", REFUSALS)
def test_refused_steps_carry_their_reason(step: Callable[[Case], object], reason: str) -> None:
    with pytest.raises(Refused) as e:
        step(base())
    assert e.value.reason == reason


def committed(condition: str, remedy: str, **marks: str) -> Outcome:
    case = base()
    plan = pick_remedy(case, pick_condition(case, marked(**marks), condition), remedy)
    return commit(case, plan)


def test_a_remedy_the_grimoire_does_not_give_for_the_condition_fizzles_for_free() -> None:
    out = committed("X", "r3")
    assert out.kind == "fizzled" and dict(out.cost) == {}


def test_the_right_condition_with_a_treating_remedy_is_cured_and_pays_its_cost() -> None:
    out = committed("X", "r1")
    assert (out.kind, dict(out.cost)) == ("cured", {"years": 2})
    assert dict(committed("X", "r2").cost) == {"sleep": 1}


def test_a_coherent_wrong_answer_worsens_and_still_pays() -> None:
    out = committed("Y", "r3")
    assert out.kind == "worsened" and out.condition == "Y" and out.remedy == "r3"
    data = base_data()
    data["remedies"][2]["cost"] = {"memories": 3}
    case = case_from_data(data)
    plan = pick_remedy(case, pick_condition(case, Plan(), "Y"), "r3")
    assert dict(commit(case, plan).cost) == {"memories": 3}


def test_marks_do_not_change_the_verdict() -> None:
    assert committed("X", "r1").kind == committed("X", "r1", a="no", b="yes").kind == "cured"
    assert committed("Y", "r3").kind == committed("Y", "r3", a="yes", b="no").kind == "worsened"


def test_commit_does_not_change_the_plan() -> None:
    case = base()
    plan = pick_remedy(case, pick_condition(case, Plan(), "X"), "r1")
    commit(case, plan)
    assert (plan.condition, plan.remedy) == ("X", "r1")


def test_when_the_truth_leaves_two_conditions_both_are_cured() -> None:
    data = base_data()
    data["conditions"][1]["has"] = {"a": "yes", "b": "no", "c": "yes", "d": "no"}
    case = case_from_data(data)
    assert survivors(case, case.truth) == ("X", "Y")
    plan = pick_remedy(case, pick_condition(case, Plan(), "Y"), "r3")
    assert commit(case, plan).kind == "cured"


def test_plans_are_frozen() -> None:
    plan = Plan()
    with pytest.raises(dataclasses.FrozenInstanceError):
        cast(Any, plan).condition = "X"
