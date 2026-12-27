"""Ids: unique within a kind, visits and scenes share one namespace, and so do ingredients and remedies.
Also the one conflict a line can have (`text` and `spans` together)."""
import copy
from typing import Any

import pytest

from tests.content_contract.build import Data, data, put
from tests.content_contract.test_format import refused


def clone(d: Data, kind: str, index: int, **changes: Any) -> Data:
    """Append a copy of the entry `kind[index]`, with `changes` applied, at the end of its kind."""
    twin = {**copy.deepcopy(d[kind][index]), **changes}
    d[kind].append(twin)
    return d


@pytest.mark.parametrize("kind", ["villagers", "ingredients", "remedies", "lines", "visits", "scenes"])
def test_a_repeated_id_within_a_kind_is_duplicate_id_at_the_repeats_id(kind: str) -> None:
    d = data()
    clone(d, kind, 0)
    error = refused(d)
    assert (error.where, error.reason) == (f"{kind}[{len(d[kind]) - 1}].id", "duplicate_id")


def test_a_scene_sharing_a_visits_id_is_a_duplicate_at_the_scene() -> None:
    d = data()
    clone(d, "scenes", 0, id="ann_visit")
    error = refused(d)
    assert (error.where, error.reason) == ("scenes[1].id", "duplicate_id")


def test_a_scene_listed_before_the_visit_it_shares_an_id_with_is_still_the_duplicate() -> None:
    d = data()
    d["scenes"].insert(0, {**copy.deepcopy(d["scenes"][0]), "id": "bo_visit"})
    error = refused(d)
    assert (error.where, error.reason) == ("scenes[0].id", "duplicate_id")


def test_a_remedy_sharing_an_ingredients_id_is_a_duplicate_at_the_remedy() -> None:
    d = data()
    d["remedies"][0]["id"] = d["ingredients"][1]["id"]
    error = refused(d)
    assert (error.where, error.reason) == ("remedies[0].id", "duplicate_id")


def test_a_line_with_text_and_spans_is_conflicting_fields_at_the_line() -> None:
    d = put(data(), ("lines", 1, "spans"), [{"text": "a"}])
    error = refused(d)
    assert (error.where, error.reason) == ("lines[1]", "conflicting_fields")
