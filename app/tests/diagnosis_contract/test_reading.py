"""The live reading and `survivors`: a mark rules out a condition only by a definite disagreement."""
import random

from gotobeds_app.minigames.diagnosis import Case, Plan, case_from_data, pencil, pick_condition, pick_remedy, reading, survivors
from tests.diagnosis_contract.gen import SEEDS, Marks, clashes_oracle, marks_of, random_case, standing_oracle, survivors_oracle


def fixed_case() -> Case:
    """Three features, four conditions: one of every kind of `has` value on f0, so each agreement rule is hit."""
    cond = [("yes", "yes", "either"), ("no", "no", "either"), ("either", "yes", "no"), ("either", "either", "either")]
    return case_from_data({
        "id": "k", "features": [{"id": f"f{i}", "name": "n"} for i in range(3)],
        "conditions": [{"id": f"c{i}", "name": "n", "ends": "e", "has": {f"f{j}": v for j, v in enumerate(row)}}
                       for i, row in enumerate(cond)],
        "remedies": [{"id": "r0", "name": "n", "outcome": "o"}], "treats": {f"c{i}": [] for i in range(4)},
        "truth": {"f0": "yes", "f1": "yes", "f2": "no"}})


def test_no_marks_rule_nothing_out() -> None:
    for seed in SEEDS[:80]:
        case = random_case(seed)
        read = reading(case, Plan())
        assert dict(read.ruled_out) == {}
        assert read.surviving == tuple(c.id for c in case.conditions)
        assert survivors(case, {}) == read.surviving


def test_reading_matches_the_documented_rule_on_random_marks() -> None:
    for seed in SEEDS:
        rng = random.Random(seed)
        case = random_case(seed)
        marks = marks_of(case, rng)
        read = reading(case, Plan(marks=marks))
        expected = {c.id: clashes_oracle(case, c.id, marks) for c in case.conditions}
        assert dict(read.ruled_out) == {k: v for k, v in expected.items() if v}
        assert read.surviving == tuple(k for k, v in expected.items() if not v)
        assert read.surviving == survivors(case, marks) == survivors_oracle(case, marks)


def test_ruled_out_features_come_in_case_feature_order() -> None:
    case = random_case(11, 10)
    plan = Plan()
    for f in reversed(case.features):
        plan = pencil(case, plan, f.id, "yes")
    order = [f.id for f in case.features]
    for feats in reading(case, plan).ruled_out.values():
        assert list(feats) == sorted(feats, key=order.index)


def test_each_agreement_rule_on_a_fixed_case() -> None:
    case = fixed_case()
    only_f0_yes = reading(case, pencil(case, Plan(), "f0", "yes"))
    assert dict(only_f0_yes.ruled_out) == {"c1": ("f0",)}
    assert only_f0_yes.surviving == ("c0", "c2", "c3")
    only_f0_no = reading(case, pencil(case, Plan(), "f0", "no"))
    assert dict(only_f0_no.ruled_out) == {"c0": ("f0",)} and only_f0_no.surviving == ("c1", "c2", "c3")
    f2_yes = reading(case, pencil(case, Plan(), "f2", "yes"))
    assert dict(f2_yes.ruled_out) == {"c2": ("f2",)}
    both = pencil(case, pencil(case, Plan(), "f1", "no"), "f2", "no")
    assert dict(reading(case, both).ruled_out) == {"c0": ("f1",), "c2": ("f1",)}
    assert survivors(case, {"f0": "yes", "f1": "yes", "f2": "no"}) == ("c0", "c2", "c3")


def test_an_all_either_condition_survives_any_marks() -> None:
    case = fixed_case()
    for f0 in ("yes", "no"):
        for f1 in ("yes", "no"):
            for f2 in ("yes", "no"):
                assert "c3" in survivors(case, {"f0": f0, "f1": f1, "f2": f2})


def test_clashes_list_every_disagreeing_feature() -> None:
    case = fixed_case()
    marks: Marks = {"f0": "no", "f1": "no", "f2": "yes"}
    ruled = reading(case, Plan(marks=marks)).ruled_out
    assert dict(ruled) == {"c0": ("f0", "f1"), "c2": ("f1", "f2")}


def test_reading_ignores_the_chosen_condition_and_remedy() -> None:
    for seed in SEEDS[:80]:
        rng = random.Random(seed)
        case = random_case(seed)
        plan = Plan(marks=marks_of(case, rng))
        picked = pick_remedy(case, pick_condition(case, plan, rng.choice(case.conditions).id), rng.choice(case.remedies).id)
        assert reading(case, picked) == reading(case, plan)


def test_the_full_truth_leaves_the_standing_conditions() -> None:
    for seed in SEEDS:
        case = random_case(seed)
        assert reading(case, Plan(marks=dict(case.truth))).surviving == standing_oracle(case)
        assert survivors(case, dict(case.truth)) == standing_oracle(case)


def test_more_marks_never_bring_a_condition_back() -> None:
    for seed in SEEDS[:80]:
        rng = random.Random(seed)
        case = random_case(seed)
        marks: Marks = {}
        alive = set(survivors(case, marks))
        for f in rng.sample([f.id for f in case.features], len(case.features)):
            marks[f] = rng.choice(["yes", "no"])
            now = set(survivors(case, marks))
            assert now <= alive
            alive = now


def test_reading_follows_a_cleared_mark() -> None:
    case = fixed_case()
    plan = pencil(case, Plan(), "f0", "yes")
    assert reading(case, pencil(case, plan, "f0", None)) == reading(case, Plan())
