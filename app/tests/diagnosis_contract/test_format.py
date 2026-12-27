"""The case format: what parses into a `Case`, and which `CaseFormatError` reason each malformed shape earns."""
import random
from typing import Any

import pytest

from gotobeds_app.minigames.diagnosis import Case, CaseFormatError, case_from_data
from tests.diagnosis_contract.gen import SEEDS, mutated, random_data

ALL_REASONS = {"missing_field", "unknown_field", "bad_type", "bad_value", "duplicate_id", "unknown_id", "too_few", "too_many"}


def base() -> dict[str, Any]:
    return random_data(random.Random(3), 4) | {"features": [{"id": "f0", "name": "a"}, {"id": "f1", "name": "b"}]} | {
        "conditions": [{"id": f"c{i}", "name": "n", "ends": "e", "has": {"f0": "yes", "f1": "either"}} for i in range(3)],
        "remedies": [{"id": "r0", "name": "n", "outcome": "o"}, {"id": "r1", "name": "n", "outcome": "o"}],
        "treats": {"c0": ["r0", "r1"], "c1": [], "c2": ["r1"]},
        "truth": {"f0": "no", "f1": "yes"},
    }


def reason_of(data: Any) -> CaseFormatError:
    with pytest.raises(CaseFormatError) as caught:
        case_from_data(data)
    assert isinstance(caught.value, ValueError)
    assert caught.value.reason in ALL_REASONS
    return caught.value


def test_generated_valid_data_round_trips_into_the_case() -> None:
    for seed in SEEDS:
        data = random_data(random.Random(seed), 10)
        case = case_from_data(data)
        assert isinstance(case, Case)
        assert case.id == data["id"]
        assert [(f.id, f.name) for f in case.features] == [(f["id"], f["name"]) for f in data["features"]]
        assert [(c.id, c.name, c.ends, dict(c.has)) for c in case.conditions] == [
            (c["id"], c["name"], c["ends"], c["has"]) for c in data["conditions"]]
        assert [(r.id, r.name, r.outcome) for r in case.remedies] == [(r["id"], r["name"], r["outcome"]) for r in data["remedies"]]
        assert {k: tuple(v) for k, v in data["treats"].items()} == {k: tuple(v) for k, v in case.treats.items()}
        assert dict(case.truth) == data["truth"]


@pytest.mark.parametrize("path", [
    [], ["features", 0], ["conditions", 2], ["remedies", 1]])
def test_an_unknown_field_is_refused_at_every_level(path: list[Any]) -> None:
    data = base()
    node = data
    for step in path:
        node = node[step]
    node["surprise"] = 1
    err = reason_of(data)
    assert err.reason == "unknown_field"
    if path:
        assert path[0] in err.where


@pytest.mark.parametrize("path, value", [
    (["id"], 5), (["features"], "f0"), (["features"], {"f0": "a"}), (["features", 0], "f0"), (["features", 0, "id"], 7),
    (["features", 0, "name"], None), (["conditions"], None), (["conditions", 0], []), (["conditions", 0, "has"], ["yes"]),
    (["conditions", 0, "name"], 3), (["conditions", 0, "ends"], 3), (["remedies", 0, "outcome"], 3),
    (["remedies", 0, "id"], 3), (["remedies"], "r0"), (["treats"], []), (["treats", "c0"], "r0"), (["treats", "c0"], None),
    (["treats", "c0", ], [7]), (["truth"], []), (["conditions", 0, "has", "f0"], 1), (["truth", "f0"], True)])
def test_a_value_of_the_wrong_kind_is_bad_type(path: list[Any], value: Any) -> None:
    assert reason_of(mutated(base(), path, value)).reason == "bad_type"


@pytest.mark.parametrize("path, value", [
    (["conditions", 0, "has", "f0"], "maybe"), (["conditions", 0, "has", "f0"], "Yes"),
    (["truth", "f0"], "either"), (["truth", "f1"], "maybe")])
def test_a_string_outside_the_allowed_marks_is_bad_value(path: list[Any], value: Any) -> None:
    assert reason_of(mutated(base(), path, value)).reason == "bad_value"


@pytest.mark.parametrize("path, ids", [
    (["features", 1, "id"], "f0"), (["conditions", 2, "id"], "c0"), (["remedies", 1, "id"], "r0")])
def test_a_repeated_id_in_one_list_is_duplicate_id(path: list[Any], ids: str) -> None:
    data = mutated(base(), path, ids)
    err = reason_of(data)
    assert err.reason == "duplicate_id"
    assert path[0] in err.where


def test_a_treats_entry_naming_no_remedy_is_unknown_id() -> None:
    err = reason_of(mutated(base(), ["treats", "c1"], ["r9"]))
    assert err.reason == "unknown_id"
    assert "treats" in err.where


def test_has_truth_and_treats_must_name_exactly_the_features_and_conditions() -> None:
    cases = [
        mutated(base(), ["conditions", 0, "has", "f1"], ...), mutated(base(), ["conditions", 0, "has", "f9"], "yes"),
        mutated(base(), ["truth", "f1"], ...), mutated(base(), ["truth", "f9"], "yes"),
        mutated(base(), ["treats", "c1"], ...), mutated(base(), ["treats", "c9"], []),
    ]
    for data in cases:
        reason_of(data)
