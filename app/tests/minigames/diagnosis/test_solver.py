"""The solver: it finds every winner, and each of the three checks fails on a planted bad case (and only that one)."""
import copy
from typing import Any

from gotobeds_app.minigames.diagnosis import (
    MAX_BLIND_SHARE, MAX_WINNERS, Answer, Case, case_from_data, check_case, min_reading, winners,
)
from tests.minigames.diagnosis.sample import base, base_data


def variant(**edits: Any) -> Case:
    """`base_data()` with the given top-level fields replaced."""
    data = copy.deepcopy(base_data())
    data.update(edits)
    return case_from_data(data)


def treats(**by_condition: list[str]) -> dict[str, list[str]]:
    return {**base_data()["treats"], **by_condition}


def test_the_base_case_passes_all_three_checks() -> None:
    v = check_case(base())
    assert v.ok and v.failures == ()
    assert (v.min_reading, v.required_reading) == (2, 2)
    assert v.blind_share == 2 / 5 <= MAX_BLIND_SHARE


def test_the_solver_finds_every_winner_and_only_winners() -> None:
    assert winners(base()) == (Answer("X", "r1"), Answer("X", "r2"))


def test_winners_follow_the_conditions_the_truth_leaves_standing() -> None:
    data = base_data()
    data["conditions"][1]["has"] = dict(data["truth"])
    assert winners(case_from_data(data)) == (Answer("X", "r1"), Answer("X", "r2"), Answer("Y", "r3"))


def test_every_winner_commits_as_cured_and_no_other_coherent_answer_does() -> None:
    from gotobeds_app.minigames.diagnosis import Plan, commit, pick_condition, pick_remedy
    case = base()
    cured = {
        Answer(c.id, r)
        for c in case.conditions for r in case.treats[c.id]
        if commit(case, pick_remedy(case, pick_condition(case, Plan(), c.id), r)).kind == "cured"
    }
    assert cured == set(winners(case))


def test_min_reading_is_the_fewest_true_marks_that_isolate() -> None:
    assert min_reading(base()) == 2


def test_no_winner_fails() -> None:
    v = check_case(variant(treats=treats(X=[])))
    assert v.winners == () and v.failures == ("no_winner",)


def test_too_many_winners_fails() -> None:
    data = base_data()
    data["remedies"][0]["cost"] = {"years": 1, "sleep": 2}
    data["remedies"][1]["cost"] = {"sleep": 1, "memories": 2}
    data["remedies"] += [
        {"id": "r4", "name": "Fourth", "cost": {"memories": 1, "years": 2}},
        {"id": "r5", "name": "Fifth", "cost": {"years": 3}},
        {"id": "r6", "name": "Sixth", "cost": {}},
    ]
    data["treats"] = {"X": ["r1", "r2", "r4", "r5"], "Y": ["r3", "r6"], "Z": ["r3", "r6"], "W": ["r3", "r6"]}
    v = check_case(case_from_data(data))
    assert len(v.winners) == MAX_WINNERS + 1 and v.failures == ("too_many_winners",)


def test_a_lone_mark_that_isolates_the_answer_is_a_shortcut_reading() -> None:
    data = base_data()
    for c in data["conditions"][1:]:
        c["has"] = {**data["truth"], "b": "yes"}
    v = check_case(case_from_data(data))
    assert v.min_reading == 1 < v.required_reading and v.failures == ("shortcut_reading",)


def test_no_mark_needed_at_all_is_a_shortcut_reading() -> None:
    data = base_data()
    data["conditions"] = data["conditions"][:1] + [
        {"id": "Y", "name": "n", "ends": "e", "has": {"a": "yes", "b": "no", "c": "yes", "d": "no"}}]
    data["treats"] = {"X": ["r1", "r2"], "Y": []}
    case = case_from_data(data)
    assert min_reading(case) == 0 and "shortcut_reading" in check_case(case).failures


def test_a_table_where_guessing_usually_wins_is_a_shortcut_guess() -> None:
    v = check_case(variant(treats=treats(Y=[], Z=[], W=[])))
    assert v.blind_share == 1.0 and v.failures == ("shortcut_guess",)


def test_the_required_reading_scales_with_the_table() -> None:
    sizes = {}
    for n in (1, 2, 3, 5, 6, 10):
        data = base_data()
        data["features"] = [{"id": f"f{i}", "name": "n"} for i in range(n)]
        for c in data["conditions"]:
            c["has"] = {f"f{i}": "either" for i in range(n)}
        data["truth"] = {f"f{i}": "yes" for i in range(n)}
        sizes[n] = check_case(case_from_data(data)).required_reading
    assert sizes == {1: 1, 2: 1, 3: 2, 5: 2, 6: 3, 10: 4}


def test_a_winner_that_is_no_dearer_than_another_in_every_kind_is_dominated() -> None:
    data = base_data()
    data["remedies"][1]["cost"] = {"years": 2, "sleep": 1}
    v = check_case(case_from_data(data))
    assert v.dominated == (Answer("X", "r2"),) and v.failures == ("dominated_winner",)


def test_winners_that_cost_the_same_dominate_each_other() -> None:
    data = base_data()
    data["remedies"][1]["cost"] = {"years": 2}
    v = check_case(case_from_data(data))
    assert v.dominated == (Answer("X", "r1"), Answer("X", "r2")) and v.failures == ("dominated_winner",)


def test_a_missing_cost_kind_counts_as_zero() -> None:
    data = base_data()
    data["remedies"][1]["cost"] = {"years": 2, "sleep": 0}
    assert check_case(case_from_data(data)).failures == ("dominated_winner",)


def test_a_lone_winner_passes_the_difference_check() -> None:
    assert check_case(variant(treats=treats(X=["r1"]))).ok


def test_several_failures_are_all_reported_in_order() -> None:
    v = check_case(variant(treats=treats(X=[], Y=[], Z=[], W=[])))
    assert v.failures == ("no_winner",) and v.blind_share == 0.0
    data = base_data()
    data["treats"] = {"X": ["r1", "r2"], "Y": [], "Z": [], "W": []}
    data["remedies"][1]["cost"] = {"years": 2}
    assert check_case(case_from_data(data)).failures == ("shortcut_guess", "dominated_winner")
