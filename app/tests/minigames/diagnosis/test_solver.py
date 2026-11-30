"""The solver: it finds every winner, and each of the four checks fails on a planted bad case (and only that one)."""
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


def decoyed(data: dict[str, Any]) -> dict[str, Any]:
    """`data` with two more decoy remedies on every decoy condition, so a larger winner set still passes the guess check."""
    data["remedies"] += [{"id": f"d{i}", "name": "n", "outcome": "od"} for i in (1, 2)]
    for c in ("Y", "Z", "W"):
        data["treats"][c] += ["d1", "d2"]
    return data


def test_the_base_case_passes_all_four_checks() -> None:
    v = check_case(base())
    assert v.ok and v.failures == () and v.standing == ("X",)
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
    data["remedies"] += [{"id": f"r{i}", "name": "n", "outcome": f"o{i}"} for i in (4, 5)]
    data["treats"]["X"] = ["r1", "r2", "r4", "r5"]
    v = check_case(case_from_data(decoyed(data)))
    assert len(v.winners) == MAX_WINNERS + 1 and v.failures == ("too_many_winners",)


def test_a_truth_that_leaves_two_conditions_standing_fails() -> None:
    data = base_data()
    data["conditions"][1]["has"] = dict(data["truth"])
    v = check_case(case_from_data(data))
    assert v.standing == ("X", "Y") and v.failures[0] == "many_conditions"


def test_a_truth_that_leaves_no_condition_standing_fails() -> None:
    data = base_data()
    data["conditions"][0]["has"] = {"a": "no", "b": "no", "c": "yes", "d": "no"}
    v = check_case(case_from_data(data))
    assert v.standing == () and v.winners == () and v.failures == ("no_condition", "no_winner")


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


def test_winners_sharing_an_outcome_fail_and_are_listed() -> None:
    data = base_data()
    data["remedies"][1]["outcome"] = "o1"
    v = check_case(case_from_data(data))
    assert v.same_outcome == (Answer("X", "r1"), Answer("X", "r2")) and v.failures == ("same_outcome",)


def test_only_the_winners_that_share_are_listed() -> None:
    data = base_data()
    data["remedies"] += [{"id": "r4", "name": "n", "outcome": "o1"}, {"id": "r5", "name": "n", "outcome": "o5"}]
    data["treats"]["X"] = ["r1", "r2", "r4"]
    v = check_case(case_from_data(decoyed(data)))
    assert v.same_outcome == (Answer("X", "r1"), Answer("X", "r4")) and v.failures == ("same_outcome",)


def test_a_decoy_remedy_may_share_an_outcome_with_a_winner() -> None:
    data = base_data()
    data["remedies"][2]["outcome"] = "o1"
    assert check_case(case_from_data(data)).ok


def test_a_lone_winner_passes_the_outcome_check() -> None:
    assert check_case(variant(treats=treats(X=["r1"]))).ok


def test_several_failures_are_all_reported_in_order() -> None:
    v = check_case(variant(treats=treats(X=[], Y=[], Z=[], W=[])))
    assert v.failures == ("no_winner",) and v.blind_share == 0.0
    data = base_data()
    data["treats"] = {"X": ["r1", "r2"], "Y": [], "Z": [], "W": []}
    data["remedies"][1]["outcome"] = "o1"
    assert check_case(case_from_data(data)).failures == ("shortcut_guess", "same_outcome")
