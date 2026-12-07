"""A dilemma case: the content marks it, its truth leaves exactly two conditions standing, both cure, and `check_case`
fails a dilemma with one or three standing and an unmarked case with two."""
import copy
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import (
    Answer, CaseFormatError, Plan, case_from_data, check_case, commit, pick_condition, pick_remedy, winners,
)


def dilemma_data(**edits: Any) -> dict[str, Any]:
    """Truth a yes, b no, c yes, d no. X and Y both stand, Z falls to `c` alone and W to `d` alone, so two marks are
    needed; X is r1's (o1), Y r2's (o2), and r3 (o3) treats both decoys."""
    def has(a: str, b: str, c: str, d: str) -> dict[str, str]:
        return {"a": a, "b": b, "c": c, "d": d}
    data: dict[str, Any] = {
        "id": "both",
        "features": [{"id": f, "name": f"Feature {f}"} for f in "abcd"],
        "conditions": [
            {"id": "X", "name": "Ex", "ends": "r1.", "has": has("yes", "either", "either", "either")},
            {"id": "Y", "name": "Why", "ends": "r2.", "has": has("either", "no", "either", "either")},
            {"id": "Z", "name": "Zed", "ends": "r3.", "has": has("either", "either", "no", "either")},
            {"id": "W", "name": "Dub", "ends": "r3.", "has": has("either", "either", "either", "yes")},
        ],
        "remedies": [{"id": f"r{i}", "name": f"R{i}", "outcome": f"o{i}"} for i in (1, 2, 3)],
        "treats": {"X": ["r1"], "Y": ["r2"], "Z": ["r3"], "W": ["r3"]},
        "truth": {"a": "yes", "b": "no", "c": "yes", "d": "no"},
        "dilemma": True,
    }
    data.update(copy.deepcopy(edits))
    return data


def test_a_dilemma_with_two_standing_passes_and_both_answers_cure() -> None:
    case = case_from_data(dilemma_data())
    v = check_case(case)
    assert case.dilemma and v.ok and v.standing == ("X", "Y")
    assert winners(case) == (Answer("X", "r1"), Answer("Y", "r2"))
    kinds = {commit(case, pick_remedy(case, pick_condition(case, Plan(), a.condition), a.remedy)).kind for a in winners(case)}
    assert kinds == {"cured"}


def test_the_same_two_standing_on_an_unmarked_case_is_many_conditions() -> None:
    data = dilemma_data()
    del data["dilemma"]
    v = check_case(case_from_data(data))
    assert not case_from_data(data).dilemma and v.failures == ("many_conditions",)


def test_a_dilemma_with_one_standing_is_lone_condition() -> None:
    data = dilemma_data()
    data["conditions"][1]["has"]["b"] = "yes"
    v = check_case(case_from_data(data))
    assert v.standing == ("X",) and v.failures[0] == "lone_condition"


def test_a_dilemma_with_three_standing_is_many_conditions() -> None:
    data = dilemma_data()
    data["conditions"][2]["has"]["c"] = "either"
    v = check_case(case_from_data(data))
    assert v.standing == ("X", "Y", "Z") and v.failures[0] == "many_conditions"


@pytest.mark.parametrize("value", [False, "yes", 1])
def test_dilemma_is_true_or_absent(value: Any) -> None:
    with pytest.raises(CaseFormatError) as raised:
        case_from_data(dilemma_data(dilemma=value))
    assert (raised.value.where, raised.value.reason) == ("dilemma", "bad_value")
