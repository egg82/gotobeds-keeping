"""`winners`, `min_reading` and `check_case`: every failure code, its order, the constants and the Verdict fields."""
import dataclasses
from functools import cache
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import (
    MAX_BLIND_SHARE, MAX_WINNERS, MIN_READING_SHARE, Answer, Case, Plan, Verdict, case_from_data, check_case, commit,
    min_reading, winners)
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


def passing() -> Case:
    """c0 is the one truth; each rival differs from it in a different single feature, so two marks are needed (of the 2
    required for three features); two winners among four coherent answers is a blind share of exactly one half."""
    return build(["yyy", "nyy", "yny"], {"c0": ["r0", "r1"], "c1": ["r2"], "c2": ["r2"]}, ["a", "b", "c"])


def test_the_constants() -> None:
    assert (MAX_WINNERS, MAX_BLIND_SHARE, MIN_READING_SHARE) == (3, 0.5, 0.4)


def test_a_passing_case_reports_every_field() -> None:
    verdict = check_case(passing())
    assert verdict == Verdict(
        standing=("c0",), winners=(Answer("c0", "r0"), Answer("c0", "r1")), min_reading=2, required_reading=2,
        blind_share=0.5, same_outcome=(), failures=())
    assert verdict.ok is True


def test_ok_is_false_exactly_when_there_are_failures() -> None:
    for case in corpus()[:100]:
        verdict = check_case(case)
        assert verdict.ok == (verdict.failures == ())


def test_a_verdict_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        check_case(passing()).failures = ()  # type: ignore[misc] -- the test asserts the runtime refusal


def test_winners_follow_the_order_treats_gives() -> None:
    case = build(["yyy", "nyy", "yny"], {"c0": ["r2", "r0", "r1"], "c1": ["r1"]}, ["a", "b", "c"])
    assert winners(case) == (Answer("c0", "r2"), Answer("c0", "r0"), Answer("c0", "r1"))


def test_winners_are_exactly_the_plans_commit_cures() -> None:
    for case in corpus():
        cured = {(c.id, r.id) for c in case.conditions for r in case.remedies
                 if commit(case, Plan(condition=c.id, remedy=r.id)).kind == "cured"}
        got = winners(case)
        assert {(a.condition, a.remedy) for a in got} == cured == set(winners_oracle(case))
        assert len(got) == len(cured)


def test_winners_of_a_single_standing_condition_keep_treats_order() -> None:
    for case in corpus():
        if len(standing_oracle(case)) == 1:
            assert [(a.condition, a.remedy) for a in winners(case)] == winners_oracle(case)


def test_min_reading_is_the_fewest_true_marks_that_keep_the_same_survivors() -> None:
    seen: set[int] = set()
    for case in corpus():
        assert min_reading(case) == min_reading_oracle(case)
        assert check_case(case).min_reading == min_reading(case)
        seen.add(min_reading(case))
    assert {0, 1, 2, 3} <= seen


def test_min_reading_is_zero_when_no_mark_is_needed() -> None:
    case = build(["eee", "eee"], {}, ["a"])
    assert min_reading(case) == 0
    assert check_case(case).min_reading == 0


def test_required_reading_is_the_ceiling_of_two_fifths_of_the_features() -> None:
    expected = {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 4, 10: 4}
    for nf, need in expected.items():
        assert check_case(build(["y" * nf, "n" * nf], {}, ["a"])).required_reading == need


def test_reading_exactly_at_the_requirement_passes_and_one_short_fails() -> None:
    assert "shortcut_reading" not in check_case(passing()).failures
    one_short = build(["yyy", "nyy", "nny"], {"c0": ["r0", "r1"], "c1": ["r2"], "c2": ["r2"]}, ["a", "b", "c"])
    verdict = check_case(one_short)
    assert (verdict.min_reading, verdict.required_reading) == (1, 2)
    assert verdict.failures == ("shortcut_reading",)


def test_a_bigger_table_needs_more_reading() -> None:
    rows = ["y" * 6] + ["y" * i + "n" + "y" * (5 - i) for i in range(2)]
    verdict = check_case(build(rows, {"c0": ["r0"]}, ["a"]))
    assert (verdict.min_reading, verdict.required_reading) == (2, 3)
    assert "shortcut_reading" in verdict.failures


def test_the_blind_share_at_exactly_the_limit_passes_and_just_over_fails() -> None:
    assert check_case(passing()).blind_share == 0.5 and "shortcut_guess" not in check_case(passing()).failures
    over = build(["yyy", "nyy", "yny"], {"c0": ["r0", "r1"], "c1": ["r2"]}, ["a", "b", "c"])
    verdict = check_case(over)
    assert verdict.blind_share == pytest.approx(2 / 3)
    assert verdict.failures == ("shortcut_guess",)


def test_blind_share_is_zero_when_the_grimoire_accepts_nothing() -> None:
    verdict = check_case(build(["yyy", "nyy", "yny"], {}, ["a"]))
    assert verdict.blind_share == 0.0
    assert verdict.failures == ("no_winner",)


def test_three_winners_pass_and_four_are_too_many() -> None:
    six = ["a", "b", "c", "d", "e", "f"]
    ok = build(["yyy", "nyy", "yny"], {"c0": ["r0", "r1", "r2"], "c1": ["r3", "r4"], "c2": ["r5"]}, six)
    assert len(winners(ok)) == 3 and check_case(ok).failures == ()
    eight = six + ["g", "h"]
    many = build(["yyy", "nyy", "yny"], {"c0": ["r0", "r1", "r2", "r3"], "c1": ["r4", "r5", "r6"], "c2": ["r7", "r6"]}, eight)
    assert len(winners(many)) == 4 and check_case(many).failures == ("too_many_winners",)


def test_no_condition_and_no_winner() -> None:
    case = build(["yyy", "nyy", "yny"], {"c0": ["r0"]}, ["a"], truth="nny")
    verdict = check_case(case)
    assert verdict.standing == () and verdict.winners == ()
    assert verdict.failures[:2] == ("no_condition", "no_winner")
    assert "many_conditions" not in verdict.failures


def test_many_conditions_lists_them_in_case_order() -> None:
    case = build(["eyy", "nyy", "yny", "yyy"], {"c0": ["r0"], "c3": ["r1"]}, ["a", "b"])
    verdict = check_case(case)
    assert verdict.standing == ("c0", "c3")
    assert "many_conditions" in verdict.failures and "no_condition" not in verdict.failures


def test_a_condition_with_nothing_listed_fails_no_winner_alone_of_the_condition_codes() -> None:
    case = build(["yyy", "nyy", "yny"], {"c1": ["r0"], "c2": ["r0"]}, ["a"])
    verdict = check_case(case)
    assert verdict.standing == ("c0",) and verdict.failures == ("no_winner",)


def test_same_outcome_lists_every_winner_sharing_one_in_winner_order() -> None:
    case = build(["yyy", "nyy", "yny"], {"c0": ["r0", "r1", "r2"], "c1": ["r3", "r4"], "c2": ["r3", "r4"]},
                 ["x", "y", "x", "p", "q"])
    verdict = check_case(case)
    assert verdict.failures == ("same_outcome",)
    assert verdict.same_outcome == (Answer("c0", "r0"), Answer("c0", "r2"))


def test_a_lone_winner_passes_the_outcome_check_and_distinct_outcomes_pass() -> None:
    lone = build(["yyy", "nyy", "yny"], {"c0": ["r0"], "c1": ["r1"], "c2": ["r1"]}, ["same", "same"])
    verdict = check_case(lone)
    assert verdict.failures == () and verdict.same_outcome == ()
    assert check_case(passing()).same_outcome == ()


def test_every_failure_is_reported_in_the_documented_order() -> None:
    case = build(["yyy", "nyy"], {"c0": ["r0", "r1", "r2", "r3"], "c1": []}, ["same"] * 4)
    verdict = check_case(case)
    assert verdict.failures == ("too_many_winners", "shortcut_reading", "shortcut_guess", "same_outcome")
    assert len(verdict.same_outcome) == 4


def test_the_no_condition_codes_come_before_the_rest() -> None:
    case = build(["yyy", "nyy"], {}, ["a"], truth="nnn")
    failures = check_case(case).failures
    assert failures[:2] == ("no_condition", "no_winner")
    assert failures == failures_oracle(case)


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
