"""Committing a plan: incomplete plans are refused; otherwise fizzled, cured or worsened by the grimoire and the truth."""
import random
from typing import Literal

import pytest

from gotobeds_app.minigames.diagnosis import Case, Outcome, Plan, Refused, commit, pencil, pick_condition, pick_remedy, reading
from tests.diagnosis_contract.gen import SEEDS, Marks, marks_of, random_case, standing_oracle


Kind = Literal["fizzled", "cured", "worsened"]


def expected_kind(case: Case, cid: str, rid: str) -> Kind:
    if rid not in case.treats[cid]:
        return "fizzled"
    return "cured" if cid in standing_oracle(case) else "worsened"


def planned(case: Case, cid: str, rid: str, marks: Marks | None = None) -> Plan:
    return pick_remedy(case, pick_condition(case, Plan(marks=marks or {}), cid), rid)


def test_an_incomplete_plan_is_refused() -> None:
    case = random_case(1)
    cid, rid = case.conditions[0].id, case.remedies[0].id
    for plan in (Plan(), pick_condition(case, Plan(), cid), pick_remedy(case, Plan(), rid),
                 pencil(case, Plan(), case.features[0].id, "yes")):
        with pytest.raises(Refused) as caught:
            commit(case, plan)
        assert caught.value.reason == "incomplete_plan"
    assert isinstance(commit(case, planned(case, cid, rid)), Outcome)


def test_every_pair_is_judged_by_grimoire_then_truth() -> None:
    kinds: set[str] = set()
    for seed in SEEDS:
        case = random_case(seed)
        for c in case.conditions:
            for r in case.remedies:
                outcome = commit(case, planned(case, c.id, r.id))
                assert outcome == Outcome(expected_kind(case, c.id, r.id), c.id, r.id)
                kinds.add(outcome.kind)
    assert kinds == {"fizzled", "cured", "worsened"}


def test_marks_and_reading_play_no_part_in_the_verdict() -> None:
    for seed in SEEDS:
        rng = random.Random(seed)
        case = random_case(seed)
        c, r = rng.choice(case.conditions).id, rng.choice(case.remedies).id
        marks = marks_of(case, rng)
        assert commit(case, planned(case, c, r, marks)) == commit(case, planned(case, c, r))


def test_a_ruled_out_true_condition_still_cures_when_listed() -> None:
    hit = 0
    for seed in SEEDS:
        case = random_case(seed)
        standing = standing_oracle(case)
        if len(standing) != 1 or not case.treats[standing[0]]:
            continue
        true_c = standing[0]
        # mark against the truth wherever the true condition shows a definite value: the player's claim, not the truth
        marks: Marks = {f: ("no" if case.truth[f] == "yes" else "yes") for f, v in case.condition(true_c).has.items() if v != "either"}
        if not marks:
            continue
        plan = planned(case, true_c, case.treats[true_c][0], marks)
        assert true_c in reading(case, plan).ruled_out
        assert commit(case, plan).kind == "cured"
        hit += 1
    assert hit > 10


def test_a_surviving_wrong_condition_is_worsened_when_listed() -> None:
    hit = 0
    for seed in SEEDS:
        case = random_case(seed)
        standing = set(standing_oracle(case))
        for c in case.conditions:
            if c.id in standing or not case.treats[c.id]:
                continue
            plan = planned(case, c.id, case.treats[c.id][0], dict(case.truth))
            assert commit(case, plan).kind == "worsened"
            hit += 1
    assert hit > 20


def test_a_fizzle_ignores_the_truth_and_gives_nothing() -> None:
    hit = 0
    for seed in SEEDS:
        case = random_case(seed)
        standing = standing_oracle(case)
        for c in case.conditions:
            for r in case.remedies:
                if r.id not in case.treats[c.id]:
                    assert commit(case, planned(case, c.id, r.id)).kind == "fizzled"
                    hit += c.id in standing
    assert hit > 20


def test_the_retry_after_a_fizzle_is_free_and_judged_afresh() -> None:
    retried = 0
    for seed in SEEDS:
        case = random_case(seed)
        for c in case.conditions:
            wrong = [r.id for r in case.remedies if r.id not in case.treats[c.id]]
            if not wrong or not case.treats[c.id]:
                continue
            plan = planned(case, c.id, wrong[0], {case.features[0].id: "yes"})
            first = commit(case, plan)
            assert first.kind == "fizzled"
            assert commit(case, plan) == first
            retry = pick_remedy(case, plan, case.treats[c.id][0])
            assert commit(case, retry) == Outcome(expected_kind(case, c.id, case.treats[c.id][0]), c.id, case.treats[c.id][0])
            assert dict(retry.marks) == dict(plan.marks) and retry.condition == plan.condition
            retried += 1
    assert retried > 50


def test_commit_leaves_the_plan_as_it_was() -> None:
    case = random_case(8)
    plan = planned(case, case.conditions[0].id, case.remedies[0].id, {case.features[0].id: "no"})
    before = (dict(plan.marks), plan.condition, plan.remedy)
    commit(case, plan)
    assert (dict(plan.marks), plan.condition, plan.remedy) == before


def test_outcomes_are_immutable_values() -> None:
    case = random_case(8)
    out = commit(case, planned(case, case.conditions[0].id, case.remedies[0].id))
    with pytest.raises(AttributeError):
        out.kind = "cured"  # type: ignore[misc] -- the test asserts the runtime refusal
    assert hash(out) == hash(Outcome(out.kind, out.condition, out.remedy))
