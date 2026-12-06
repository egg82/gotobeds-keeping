"""The case format: valid data loads; every kind of bad data is refused with its path and reason."""
import copy
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import CaseFormatError, case_from_data
from tests.minigames.diagnosis.sample import base_data


def refusal(data: Any) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    return e.value.where, e.value.reason


def mutated(path: list[Any], value: Any) -> dict[str, Any]:
    data = copy.deepcopy(base_data())
    node: Any = data
    for key in path[:-1]:
        node = node[key]
    if value is DELETE:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return data


DELETE = object()


def test_valid_data_loads_with_every_field() -> None:
    case = case_from_data(base_data())
    assert case.id == "base"
    assert [f.id for f in case.features] == ["a", "b", "c", "d"]
    assert case.condition("X").has["c"] == "either"
    assert case.remedy("r1").outcome == "o1"
    assert case.treats["X"] == ("r1", "r2")
    assert case.truth["b"] == "no"


def test_loaded_values_are_read_only() -> None:
    case = case_from_data(base_data())
    assert not hasattr(case.truth, "__setitem__") and not hasattr(case.condition("X").has, "__setitem__")


@pytest.mark.parametrize("field", ["id", "features", "conditions", "remedies", "treats", "truth"])
def test_a_missing_top_field_is_refused(field: str) -> None:
    assert refusal(mutated([field], DELETE)) == (field, "missing_field")


def test_an_unknown_top_field_is_refused() -> None:
    assert refusal({**base_data(), "answer": "X"}) == ("answer", "unknown_field")


@pytest.mark.parametrize("path,where", [
    (["features", 0, "colour"], "features[0].colour"),
    (["conditions", 1, "colour"], "conditions[1].colour"),
    (["remedies", 2, "colour"], "remedies[2].colour"),
])
def test_an_unknown_nested_field_is_refused(path: list[Any], where: str) -> None:
    assert refusal(mutated(path, "x")) == (where, "unknown_field")


@pytest.mark.parametrize("path,where", [
    (["features", 0, "name"], "features[0].name"),
    (["conditions", 0, "ends"], "conditions[0].ends"),
    (["conditions", 0, "has"], "conditions[0].has"),
    (["remedies", 1, "outcome"], "remedies[1].outcome"),
])
def test_a_missing_nested_field_is_refused(path: list[Any], where: str) -> None:
    assert refusal(mutated(path, DELETE)) == (where, "missing_field")


def test_has_must_name_every_feature_and_nothing_else() -> None:
    assert refusal(mutated(["conditions", 0, "has", "d"], DELETE)) == ("conditions[0].has.d", "missing_field")
    assert refusal(mutated(["conditions", 0, "has", "e"], "yes")) == ("conditions[0].has.e", "unknown_id")


def test_has_values_are_yes_no_either() -> None:
    assert refusal(mutated(["conditions", 0, "has", "a"], "maybe")) == ("conditions[0].has.a", "bad_value")
    assert refusal(mutated(["conditions", 0, "has", "a"], 1)) == ("conditions[0].has.a", "bad_type")


def test_truth_names_every_feature_with_yes_or_no() -> None:
    assert refusal(mutated(["truth", "a"], DELETE)) == ("truth.a", "missing_field")
    assert refusal(mutated(["truth", "e"], "yes")) == ("truth.e", "unknown_id")
    assert refusal(mutated(["truth", "a"], "either")) == ("truth.a", "bad_value")


def test_treats_names_every_condition_and_known_remedies() -> None:
    assert refusal(mutated(["treats", "Y"], DELETE)) == ("treats.Y", "missing_field")
    assert refusal(mutated(["treats", "V"], [])) == ("treats.V", "unknown_id")
    assert refusal(mutated(["treats", "X"], ["r9"])) == ("treats.X", "unknown_id")
    assert refusal(mutated(["treats", "X"], ["r1", "r1"])) == ("treats.X", "duplicate_id")


@pytest.mark.parametrize("path,where", [
    (["features", 1, "id"], "features"),
    (["conditions", 1, "id"], "conditions"),
    (["remedies", 1, "id"], "remedies"),
])
def test_duplicate_ids_are_refused(path: list[Any], where: str) -> None:
    node = base_data()
    first = node[path[0]][0]["id"]
    assert refusal(mutated(path, first)) == (where, "duplicate_id")


def test_an_outcome_must_be_a_non_empty_string_and_may_repeat() -> None:
    assert refusal(mutated(["remedies", 0, "outcome"], "")) == ("remedies[0].outcome", "bad_type")
    assert refusal(mutated(["remedies", 0, "outcome"], 3)) == ("remedies[0].outcome", "bad_type")
    assert refusal(mutated(["remedies", 0, "cost"], {})) == ("remedies[0].cost", "unknown_field")
    assert case_from_data(mutated(["remedies", 0, "outcome"], "o2")).remedy("r1").outcome == "o2"


def test_an_empty_id_or_wrong_type_is_refused() -> None:
    assert refusal(mutated(["id"], "")) == ("id", "bad_type")
    assert refusal(mutated(["features"], "abcd")) == ("features", "bad_type")
    assert refusal([]) == ("", "bad_type")


def test_size_bounds_on_features_and_conditions() -> None:
    assert refusal(mutated(["conditions"], base_data()["conditions"][:1])) == ("conditions", "too_few")
    assert refusal(mutated(["features"], [])) == ("features", "too_few")
    many = [{"id": f"f{i}", "name": "n"} for i in range(11)]
    assert refusal(mutated(["features"], many)) == ("features", "too_many")


def test_a_feature_may_name_the_ring_that_is_its_evidence() -> None:
    assert case_from_data(base_data()).features[0].ring is None
    assert case_from_data(mutated(["features", 0, "ring"], "kit")).features[0].ring == "kit"
    assert refusal(mutated(["features", 0, "ring"], "")) == ("features[0].ring", "bad_type")
    assert refusal(mutated(["features", 0, "ring"], 3)) == ("features[0].ring", "bad_type")
