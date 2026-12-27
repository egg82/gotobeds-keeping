"""A feature may name the ring that is its evidence. The rest of the format is `tests/diagnosis_contract/test_format.py`."""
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


def test_a_feature_may_name_the_ring_that_is_its_evidence() -> None:
    assert case_from_data(base_data()).features[0].ring is None
    assert case_from_data(mutated(["features", 0, "ring"], "kit")).features[0].ring == "kit"
    assert refusal(mutated(["features", 0, "ring"], "")) == ("features[0].ring", "bad_type")
    assert refusal(mutated(["features", 0, "ring"], 3)) == ("features[0].ring", "bad_type")
