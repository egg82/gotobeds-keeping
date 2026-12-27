"""`winners` and `check_case` over the generated cases: every failure code, and each limit from both sides."""
from functools import cache
from typing import Any


from gotobeds_app.minigames.diagnosis import Case, Plan, Verdict, case_from_data, check_case, commit, winners
from tests.diagnosis_contract.gen import (
    SEEDS, failures_oracle, min_reading_oracle, random_case, required_reading, same_outcome_oracle, standing_oracle,
    winners_oracle)

@cache
def corpus() -> tuple[Case, ...]:
    return tuple(random_case(s) for s in SEEDS)


def build(rows: list[str], treats: dict[str, list[str]], outcomes: list[str], truth: str | None = None) -> Case:
    """Conditions c0.. from `rows` (one letter per feature: y, n or e); features f0..; remedies r0.. with `outcomes`."""
    nf = len(rows[0])
    word = {"y": "yes", "n": "no", "e": "either"}
    data: dict[str, Any] = {
        "id": "k", "features": [{"id": f"f{i}", "name": "n"} for i in range(nf)],
        "conditions": [{"id": f"c{i}", "name": "n", "ends": "e", "has": {f"f{j}": word[ch] for j, ch in enumerate(row)}}
                       for i, row in enumerate(rows)],
        "remedies": [{"id": f"r{i}", "name": "n", "outcome": o} for i, o in enumerate(outcomes)],
        "treats": {f"c{i}": treats.get(f"c{i}", []) for i in range(len(rows))},
        "truth": {f"f{j}": word[ch] for j, ch in enumerate(truth or "y" * nf)}}
    return case_from_data(data)


def test_winners_are_exactly_the_plans_commit_cures() -> None:
    for case in corpus():
        cured = {(c.id, r.id) for c in case.conditions for r in case.remedies
                 if commit(case, Plan(condition=c.id, remedy=r.id)).kind == "cured"}
        got = winners(case)
        assert {(a.condition, a.remedy) for a in got} == cured == set(winners_oracle(case))
        assert len(got) == len(cured)


def test_required_reading_is_the_ceiling_of_two_fifths_of_the_features() -> None:
    expected = {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 4, 10: 4}
    for nf, need in expected.items():
        assert check_case(build(["y" * nf, "n" * nf], {}, ["a"])).required_reading == need


def test_check_case_matches_the_documented_checks_on_generated_cases() -> None:
    seen: set[str] = set()
    boundaries: set[str] = set()
    passes = 0
    for case in corpus():
        verdict = check_case(case)
        # with several conditions standing, whether one remedy cures two of them shares an outcome is not in the contract
        assert tuple(f for f in verdict.failures if f != "same_outcome" or len(standing_oracle(case)) == 1) == failures_oracle(case)
        assert verdict.standing == standing_oracle(case)
        assert verdict.winners == winners(case)
        assert (verdict.min_reading, verdict.required_reading) == (min_reading_oracle(case), required_reading(case))
        coherent = sum(len(v) for v in case.treats.values())
        assert verdict.blind_share == (len(winners_oracle(case)) / coherent if coherent else 0.0)
        if len(standing_oracle(case)) == 1:
            assert [(a.condition, a.remedy) for a in verdict.same_outcome] == same_outcome_oracle(case)
        seen.update(verdict.failures)
        passes += verdict.ok
        boundaries.update(boundary_marks(case, verdict))
    assert seen == {"no_condition", "many_conditions", "no_winner", "too_many_winners", "shortcut_reading",
                    "shortcut_guess", "same_outcome"}
    assert passes >= 10
    assert boundaries == {"3 winners", "4 winners", "share 1/2", "reading at limit", "reading below limit"}


def boundary_marks(case: Case, verdict: Verdict) -> set[str]:
    """Which limits this generated case sits on, so the corpus is shown to reach each side of each boundary."""
    marks: set[str] = set()
    marks.update({3: {"3 winners"}, 4: {"4 winners"}}.get(len(verdict.winners), set[str]()))
    if verdict.blind_share == 0.5:
        marks.add("share 1/2")
    if verdict.min_reading == verdict.required_reading:
        marks.add("reading at limit")
    if verdict.min_reading == verdict.required_reading - 1:
        marks.add("reading below limit")
    return marks
