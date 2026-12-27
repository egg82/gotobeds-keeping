"""Plan-then-commit stepping: pencil, pick_condition and pick_remedy return new plans, are free, and refuse by code."""
import dataclasses
import random

import pytest

from gotobeds_app.minigames.diagnosis import Plan, Refused, pencil, pick_condition, pick_remedy
from tests.diagnosis_contract.gen import SEEDS, marks_of, random_case


def test_pencil_marks_a_feature_and_leaves_the_rest_alone() -> None:
    for seed in SEEDS:
        rng = random.Random(seed)
        case = random_case(seed)
        plan = Plan(marks=marks_of(case, rng))
        plan = pick_remedy(case, pick_condition(case, plan, case.conditions[0].id), case.remedies[0].id)
        feature = rng.choice(case.features).id
        for mark in ("yes", "no"):
            after = pencil(case, plan, feature, mark)
            assert after.marks[feature] == mark
            assert {k: v for k, v in after.marks.items() if k != feature} == {k: v for k, v in plan.marks.items() if k != feature}
            assert (after.condition, after.remedy) == (plan.condition, plan.remedy)


def test_pencil_overwrites_and_none_clears() -> None:
    case = random_case(1)
    f = case.features[0].id
    plan = pencil(case, pencil(case, Plan(), f, "yes"), f, "no")
    assert dict(plan.marks) == {f: "no"}
    cleared = pencil(case, plan, f, None)
    assert dict(cleared.marks) == {} and f not in cleared.marks
    assert pencil(case, cleared, f, None) == cleared


def test_picks_set_and_clear_and_keep_everything_else() -> None:
    for seed in SEEDS[:80]:
        rng = random.Random(seed)
        case = random_case(seed)
        base = Plan(marks=marks_of(case, rng))
        cid, rid = rng.choice(case.conditions).id, rng.choice(case.remedies).id
        with_c = pick_condition(case, base, cid)
        assert (with_c.condition, with_c.remedy, dict(with_c.marks)) == (cid, None, dict(base.marks))
        both = pick_remedy(case, with_c, rid)
        assert (both.condition, both.remedy, dict(both.marks)) == (cid, rid, dict(base.marks))
        other = rng.choice(case.conditions).id
        assert pick_condition(case, both, other).remedy == rid
        assert pick_remedy(case, both, None) == with_c
        assert pick_condition(case, both, None) == dataclasses.replace(both, condition=None)
        assert pick_remedy(case, with_c, rid) == both


@pytest.mark.parametrize("bad", ["either", "maybe", "", "YES", "true", 1])
def test_an_unusable_mark_is_refused_bad_mark(bad: object) -> None:
    case = random_case(2)
    with pytest.raises(Refused) as caught:
        pencil(case, Plan(), case.features[0].id, bad)  # type: ignore[arg-type] -- the test asserts the runtime refusal
    assert caught.value.reason == "bad_mark"


def test_an_unknown_feature_is_refused() -> None:
    case = random_case(2)
    known_other = case.conditions[0].id
    for bad in ("nope", "", known_other, case.remedies[0].id):
        for mark in ("yes", "no", None):
            with pytest.raises(Refused) as caught:
                pencil(case, Plan(), bad, mark)
            assert caught.value.reason == "unknown_feature"


def test_an_unknown_condition_or_remedy_is_refused() -> None:
    case = random_case(2)
    for bad in ("nope", "", case.features[0].id, case.remedies[0].id):
        with pytest.raises(Refused) as caught:
            pick_condition(case, Plan(), bad)
        assert caught.value.reason == "unknown_condition"
    for bad in ("nope", "", case.features[0].id, case.conditions[0].id):
        with pytest.raises(Refused) as caught:
            pick_remedy(case, Plan(), bad)
        assert caught.value.reason == "unknown_remedy"
