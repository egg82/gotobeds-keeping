"""Recipes and a reply's `hands_over`: their format, and the checks across kinds."""
from typing import Any

import pytest

from gotobeds_app.engine import Recipe, Slot
from tests.content_contract.build import GONE, Data, content, data, line, listing, put
from tests.content_contract.test_format import refused

Path = tuple[str | int, ...]


def with_recipe(**changes: Any) -> Data:
    """`data()` plus one sound recipe, `balm` from mint, and the shop's `unchanged` line it may use (said by nothing
    else); `fern` is the kept ingredient."""
    d = data()
    d["lines"].append(line("shop_unchanged", "shop", "Still there."))
    recipe: Data = {"id": "balm", "inputs": {"mint": 2}, "hours": 2, "makes": "balm",
                    "known_from": {"day": 1, "slot": "afternoon"}, "source": "draft"}
    d["recipes"].append({**recipe, **changes})
    return d


def kept_recipe() -> Data:
    return with_recipe(inputs={"mint": 1, "fern": 1}, unchanged="shop_unchanged")


def test_a_sound_recipe_parses_to_its_fields() -> None:
    recipe = content(kept_recipe()).recipes[0]
    assert recipe == Recipe(id="balm", inputs=(("mint", 1), ("fern", 1)), hours=(2,), makes="balm",
                            unchanged="shop_unchanged", known_day=1, known_slot=Slot.AFTERNOON, source="draft")
    assert listing(kept_recipe()) == []


def test_a_known_from_keyed_on_a_beat_is_the_day_and_slot_that_beat_is_placed_in() -> None:
    d = put(kept_recipe(), ("recipes", 0, "known_from"), {"beat": "bo_visit"})
    assert (content(d).recipes[0].known_day, content(d).recipes[0].known_slot) == (1, Slot.AFTERNOON)
    d["days"]["played"].append({"after": {"beat": "bo_visit", "days": 3}, "morning": ["dusk"], "afternoon": [], "night": [],
                                "source": "draft"})
    d["days"]["unplaced"] = []
    assert (content(put(d, ("recipes", 0, "known_from"), {"beat": "dusk"})).recipes[0].known_day) == 4
    assert listing(d) == []


FORMAT: list[tuple[Path, Any, str, str]] = [
    (("recipes", 0, "known_from"), GONE, "recipes[0].known_from", "missing_field"),
    (("recipes", 0, "inputs"), {}, "recipes[0].inputs", "bad_value"),
    (("recipes", 0, "inputs", "mint"), 0, "recipes[0].inputs.mint", "bad_value"),
    (("recipes", 0, "inputs", "mint"), True, "recipes[0].inputs.mint", "bad_type"),
    (("recipes", 0, "hours"), 0, "recipes[0].hours", "bad_value"),
    (("recipes", 0, "hours"), [], "recipes[0].hours", "bad_value"),
    (("recipes", 0, "hours"), [2, 0], "recipes[0].hours[1]", "bad_value"),
    (("recipes", 0, "hours"), [2, 3], "recipes[0].hours[1]", "bad_value"),
    (("recipes", 0, "known_from", "day"), 0, "recipes[0].known_from.day", "bad_value"),
    (("recipes", 0, "known_from", "slot"), "noon", "recipes[0].known_from.slot", "bad_value"),
    (("recipes", 0, "known_from"), {"beat": "nobody"}, "recipes[0].known_from.beat", "bad_value"),
    (("recipes", 0, "known_from"), {"beat": "dusk"}, "recipes[0].known_from.beat", "bad_value"),
    (("recipes", 0, "known_from"), {"beat": "bo_visit", "day": 1}, "recipes[0].known_from.day", "unknown_field"),
    (("recipes", 0, "unchanged"), "", "recipes[0].unchanged", "bad_type"),
    (("recipes", 0, "kept"), True, "recipes[0].kept", "unknown_field"),
    (("remedies", 0, "on_hand"), -1, "remedies[0].on_hand", "bad_value"),
    (("visits", 0, "on_outcome", "o_tea", "hands_over"), "", "visits[0].on_outcome.o_tea.hands_over", "bad_type"),
]


@pytest.mark.parametrize("fault", FORMAT, ids=lambda f: f"{f[2]}:{f[3]}")
def test_a_malformed_recipe_field_is_refused_at_its_path(fault: tuple[Path, Any, str, str]) -> None:
    path, value, where, reason = fault
    error = refused(put(with_recipe(), path, value))
    assert (error.where, error.reason) == (where, reason)


def test_a_repeated_recipe_id_is_a_duplicate() -> None:
    d = with_recipe()
    d["recipes"].append(dict(d["recipes"][0]))
    error = refused(d)
    assert (error.where, error.reason) == ("recipes[1].id", "duplicate_id")


CHECKS: list[tuple[Path, Any, list[tuple[str, str]]]] = [
    (("recipes", 0, "inputs"), {"nothing": 1}, [("recipes[0].inputs.nothing", "unknown_id"), ("lines[8]", "unused_line")]),
    (("recipes", 0, "makes"), "mint", [("recipes[0].makes", "unknown_id"), ("lines[8]", "unused_line")]),
    (("recipes", 0, "unchanged"), "no_line", [("recipes[0].unchanged", "unknown_id"), ("lines[8]", "unused_line")]),
    (("recipes", 0, "unchanged"), "ann_plain", [("recipes[0]:ann_plain", "wrong_speaker"), ("lines[8]", "unused_line")]),
    (("recipes", 0, "inputs"), {"fern": 1}, [("lines[8]", "unused_line"), ("recipes[0].unchanged", "missing_unchanged")]),
    (("visits", 0, "on_outcome", "o_tea", "hands_over"), "mint",
     [("visits[0].on_outcome.o_tea.hands_over", "unknown_id"), ("lines[8]", "unused_line"), ("visits[0].returns", "no_return")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f"{f[2][0][0]}:{f[2][0][1]}")
def test_a_planted_bad_recipe_fails_the_checks(fault: tuple[Path, Any, list[tuple[str, str]]]) -> None:
    path, value, expected = fault
    d = put(with_recipe(), path, value)
    assert [(w, r) for w, r, _ in listing(d)] == expected


def test_an_unchanged_line_is_heard_through_the_recipe_alone() -> None:
    assert listing(kept_recipe()) == []
    assert ("lines[8]", "unused_line", ()) in listing(with_recipe())
