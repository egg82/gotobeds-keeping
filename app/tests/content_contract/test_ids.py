"""Ids: unique within a kind, visits and scenes share one namespace, and the other kinds do not collide with each other.
Also the one conflict a line can have (`text` and `spans` together) and the per-kind parsers' `where` prefix."""
import copy
from typing import Any

import pytest

from gotobeds_app.engine import (
    ContentFormatError,
    days_from_data,
    ingredient_from_data,
    line_from_data,
    remedy_from_data,
    scene_from_data,
    villager_from_data,
    visit_from_data,
)
from tests.content_contract.build import Data, content, data, put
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


def test_the_repeat_is_reported_not_the_first_use() -> None:
    d = data()
    d["lines"].insert(2, copy.deepcopy(d["lines"][0]))
    assert refused(d).where == "lines[2].id"


def test_the_first_repeat_is_the_one_reported() -> None:
    d = data()
    clone(d, "villagers", 0)
    clone(d, "villagers", 1)
    assert refused(d).where == "villagers[2].id"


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


def test_a_scene_sharing_an_earlier_scenes_id_is_a_duplicate() -> None:
    d = data()
    clone(d, "scenes", 0, id="other")
    clone(d, "scenes", 0, id="other")
    assert refused(d).where == "scenes[2].id"


@pytest.mark.parametrize("pair", [
    ("villagers", 0, "lines", 0),
    ("villagers", 0, "ingredients", 0),
    ("lines", 0, "remedies", 0),
    ("lines", 0, "visits", 0),
    ("remedies", 0, "scenes", 0),
    ("villagers", 0, "visits", 0),
])
def test_an_id_may_be_reused_across_kinds_that_are_not_the_beats(pair: tuple[str, int, str, int]) -> None:
    a_kind, a_index, b_kind, b_index = pair
    d = data()
    d[b_kind][b_index]["id"] = d[a_kind][a_index]["id"]
    content(d)


def test_a_beat_id_equal_to_a_line_id_parses() -> None:
    d = data()
    d["scenes"][0]["id"] = "ann_ask"
    content(d)


def test_a_line_with_text_and_spans_is_conflicting_fields_at_the_line() -> None:
    d = put(data(), ("lines", 1, "spans"), [{"text": "a"}])
    error = refused(d)
    assert (error.where, error.reason) == ("lines[1]", "conflicting_fields")


def test_a_line_with_neither_text_nor_spans_is_refused_as_a_missing_field() -> None:
    d = data()
    del d["lines"][1]["text"]
    error = refused(d)
    assert error.reason == "missing_field" and error.where.startswith("lines[1]")


PARSERS: list[tuple[Any, str, Data, str]] = [
    (villager_from_data, "villagers[7]", {"id": "a", "name": "A", "role": "boss", "source": "draft"}, "role"),
    (ingredient_from_data, "ingredients[7]", {"id": "a", "name": "A", "from": [], "source": "draft"}, "from"),
    (remedy_from_data, "remedies[7]", {"id": "a", "name": "A", "source": "nope"}, "source"),
    (line_from_data, "lines[7]", {"id": "a", "speaker": "x", "mood": "sad", "source": "draft", "text": "t"}, "mood"),
    (visit_from_data, "visits[7]", {"id": "a", "villager": "x", "kind": "swap", "source": "draft"}, "kind"),
    (scene_from_data, "scenes[7]", {"id": "a", "cast": [""], "lines": [], "source": "draft"}, "cast[0]"),
    (scene_from_data, "scenes[7]", {"id": "a", "cast": [], "lines": [], "source": "draft", "when": {"beat": "b", "is": []}},
     "when.is"),
    (days_from_data, "days", {"played": [], "unplaced": [{"beat": "a", "week": 0, "source": "draft"}]},
     "unplaced[0].week"),
]


@pytest.mark.parametrize("parser, prefix, bad, tail", PARSERS, ids=lambda x: x if isinstance(x, str) else "")
def test_each_kinds_parser_prefixes_where_to_every_error_path(parser: Any, prefix: str, bad: Data, tail: str) -> None:
    with pytest.raises(ContentFormatError) as caught:
        parser(bad, prefix)
    assert caught.value.where == f"{prefix}.{tail}"
    with pytest.raises(ContentFormatError) as bare:
        parser(bad)
    assert bare.value.where == tail


def test_a_kind_parser_given_a_non_object_reports_bad_type_at_the_prefix() -> None:
    with pytest.raises(ContentFormatError) as caught:
        villager_from_data(["ann"], "villagers[2]")
    assert (caught.value.where, caught.value.reason) == ("villagers[2]", "bad_type")
