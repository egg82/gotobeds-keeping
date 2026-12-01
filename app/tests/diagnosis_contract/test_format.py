"""The case format: what parses into a `Case`, and which `CaseFormatError` reason each malformed shape earns."""
import copy
import dataclasses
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


def test_treats_order_and_empty_entries_are_kept() -> None:
    case = case_from_data(base())
    assert case.treats["c0"] == ("r0", "r1") and case.treats["c1"] == () and case.treats["c2"] == ("r1",)
    assert case.condition("c1").id == "c1" and case.remedy("r1").id == "r1"


def test_parsing_does_not_change_the_data_and_the_case_does_not_follow_later_edits() -> None:
    data = base()
    frozen_copy = copy.deepcopy(data)
    case = case_from_data(data)
    assert data == frozen_copy
    data["conditions"][0]["has"]["f0"] = "no"
    data["truth"]["f0"] = "yes"
    data["treats"]["c0"].append("r0")
    assert case == case_from_data(frozen_copy)


def test_a_repeated_outcome_is_allowed() -> None:
    case = case_from_data(base())
    assert case.remedy("r0").outcome == case.remedy("r1").outcome


def test_ten_features_and_two_conditions_are_the_limits() -> None:
    data = random_data(random.Random(5), 10)
    nf = 10
    data["features"] = [{"id": f"f{i}", "name": "x"} for i in range(nf)]
    for c in data["conditions"]:
        c["has"] = {f"f{i}": "yes" for i in range(nf)}
    data["truth"] = {f"f{i}": "no" for i in range(nf)}
    data["conditions"] = data["conditions"][:2]
    data["treats"] = {c["id"]: [] for c in data["conditions"]}
    assert len(case_from_data(data).features) == 10
    assert len(case_from_data(data).conditions) == 2


def test_eleven_features_are_too_many() -> None:
    data = base()
    data["features"] = [{"id": f"f{i}", "name": "x"} for i in range(11)]
    for c in data["conditions"]:
        c["has"] = {f"f{i}": "yes" for i in range(11)}
    data["truth"] = {f"f{i}": "no" for i in range(11)}
    assert reason_of(data).reason == "too_many"


@pytest.mark.parametrize("keep", [0, 1])
def test_fewer_than_two_conditions_are_too_few(keep: int) -> None:
    data = base()
    data["conditions"] = data["conditions"][:keep]
    data["treats"] = {c["id"]: data["treats"][c["id"]] for c in data["conditions"]}
    assert reason_of(data).reason == "too_few"


def test_no_features_are_too_few() -> None:
    data = base()
    data["features"] = []
    for c in data["conditions"]:
        c["has"] = {}
    data["truth"] = {}
    assert reason_of(data).reason == "too_few"


@pytest.mark.parametrize("path", [["id"], ["features"], ["conditions"], ["remedies"], ["treats"], ["truth"]])
def test_a_missing_top_level_field_is_missing_field(path: list[Any]) -> None:
    assert reason_of(mutated(base(), path, ...)).reason == "missing_field"


@pytest.mark.parametrize("path", [
    ["features", 1, "id"], ["features", 0, "name"], ["conditions", 1, "id"], ["conditions", 1, "name"],
    ["conditions", 1, "ends"], ["conditions", 1, "has"], ["remedies", 1, "id"], ["remedies", 0, "name"],
    ["remedies", 1, "outcome"]])
def test_a_missing_nested_field_is_missing_field_and_names_its_parent(path: list[Any]) -> None:
    err = reason_of(mutated(base(), path, ...))
    assert err.reason == "missing_field"
    assert path[0] in err.where and f"[{path[1]}]" in err.where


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


def test_data_that_is_not_a_dict_is_refused() -> None:
    junk: list[object] = [None, [], "case", 5]
    for item in junk:
        reason_of(item)


@pytest.mark.parametrize("path, value", [
    (["conditions", 0, "has", "f0"], "maybe"), (["conditions", 0, "has", "f0"], "Yes"),
    (["truth", "f0"], "either"), (["truth", "f1"], "maybe")])
def test_a_string_outside_the_allowed_marks_is_bad_value(path: list[Any], value: Any) -> None:
    assert reason_of(mutated(base(), path, value)).reason == "bad_value"


@pytest.mark.parametrize("path", [
    ["id"], ["features", 0, "id"], ["conditions", 0, "id"], ["remedies", 0, "id"], ["remedies", 0, "outcome"]])
def test_an_empty_id_or_outcome_is_refused(path: list[Any]) -> None:
    assert reason_of(mutated(base(), path, "")).reason in {"bad_value", "bad_type"}


@pytest.mark.parametrize("path, ids", [
    (["features", 1, "id"], "f0"), (["conditions", 2, "id"], "c0"), (["remedies", 1, "id"], "r0")])
def test_a_repeated_id_in_one_list_is_duplicate_id(path: list[Any], ids: str) -> None:
    data = mutated(base(), path, ids)
    err = reason_of(data)
    assert err.reason == "duplicate_id"
    assert path[0] in err.where


def test_the_same_id_in_different_lists_is_fine() -> None:
    data = base()
    data["remedies"][0]["id"] = "c0"
    data["treats"]["c0"] = ["c0", "r1"]
    assert case_from_data(data).remedy("c0").name == "n"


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


def test_a_case_and_its_parts_are_immutable() -> None:
    case = case_from_data(base())
    for target, attr in [(case, "id"), (case.features[0], "name"), (case.conditions[0], "ends"), (case.remedies[0], "outcome")]:
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(target, attr, "x")
    with pytest.raises(TypeError):
        case.truth["f0"] = "yes"  # type: ignore[index] -- the test asserts the runtime refusal
    with pytest.raises(TypeError):
        case.conditions[0].has["f0"] = "no"  # type: ignore[index] -- the test asserts the runtime refusal
    with pytest.raises(TypeError):
        case.treats["c0"] = ()  # type: ignore[index] -- the test asserts the runtime refusal


def test_a_remedy_may_say_what_was_done_and_says_it_in_words() -> None:
    data = base()
    data["remedies"][0]["did"] = "Gave her the tonic."
    assert [r.did for r in case_from_data(data).remedies] == ["Gave her the tonic.", None]
    data["remedies"][0]["did"] = ""
    e = reason_of(data)
    assert (e.where, e.reason) == ("remedies[0].did", "bad_type")
