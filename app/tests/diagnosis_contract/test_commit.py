"""Committing a plan: incomplete plans are refused; otherwise fizzled, cured or worsened by the grimoire and the truth."""
import random
from typing import Literal

import pytest

from gotobeds_app.minigames.diagnosis import Case, Outcome, Plan, Refused, commit, pencil, pick_condition, pick_remedy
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
