"""The content format's refusals: each fault is reported at its path with one of the documented reasons."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import GONE, Data, content, data, put

Path = tuple[str | int, ...]
Case = tuple[Path, Any, str, str]  # (where to plant the value, the value, expected where, expected reason)

MISSING: list[Case] = [
    (("villagers", 0, "role"), GONE, "villagers[0].role", "missing_field"),
    (("lines", 2, "mood"), GONE, "lines[2].mood", "missing_field"),
    (("visits", 0, "case"), GONE, "visits[0].case", "missing_field"),
    (("visits", 0, "on_outcome"), GONE, "visits[0].on_outcome", "missing_field"),
    (("days", "unplaced"), GONE, "days.unplaced", "missing_field"),
    (("days",), GONE, "days", "missing_field"),
]

UNKNOWN: list[Case] = [
    (("extra",), 1, "extra", "unknown_field"),
    (("villagers", 0, "age"), 3, "villagers[0].age", "unknown_field"),
    (("ingredients", 0, "price"), 3, "ingredients[0].price", "unknown_field"),
    (("ingredients", 1, "from", 0, "villager"), "ann", "ingredients[1].from[0].villager", "unknown_field"),
    (("remedies", 0, "price"), 3, "remedies[0].price", "unknown_field"),
    (("lines", 0, "volume"), 3, "lines[0].volume", "unknown_field"),
    (("lines", 0, "spans", 0, "colour"), "red", "lines[0].spans[0].colour", "unknown_field"),
    (("lines", 0, "spans", 1, "points_at", 0, "extra"), 1, "lines[0].spans[1].points_at[0].extra", "unknown_field"),
    (("visits", 0, "offers"), ["mint"], "visits[0].offers", "unknown_field"),
    (("visits", 0, "on_outcome", "o_tea", "mood"), "glad", "visits[0].on_outcome.o_tea.mood", "unknown_field"),
    (("visits", 1, "case"), "case_a", "visits[1].case", "unknown_field"),
    (("visits", 1, "guided"), False, "visits[1].guided", "unknown_field"),
    (("visits", 1, "due_in_days"), 3, "visits[1].due_in_days", "unknown_field"),
    (("scenes", 0, "speaker"), "ann", "scenes[0].speaker", "unknown_field"),
    (("days", "weeks"), [], "days.weeks", "unknown_field"),
    (("days", "played", 0, "evening"), [], "days.played[0].evening", "unknown_field"),
    (("days", "unplaced", 0, "day"), 3, "days.unplaced[0].day", "unknown_field"),
]

BAD_TYPE: list[Case] = [
    (("villagers", 0, "name"), "", "villagers[0].name", "bad_type"),
    (("villagers", 0, "name"), 7, "villagers[0].name", "bad_type"),
    (("villagers", 0, "portrait"), "", "villagers[0].portrait", "bad_type"),
    (("ingredients", 1, "kept"), "yes", "ingredients[1].kept", "bad_type"),
    (("ingredients", 1, "on_hand"), True, "ingredients[1].on_hand", "bad_type"),
    (("ingredients", 1, "on_hand"), "2", "ingredients[1].on_hand", "bad_type"),
    (("ingredients", 1, "icon"), "", "ingredients[1].icon", "bad_type"),
    (("remedies", 0, "icon"), "", "remedies[0].icon", "bad_type"),
    (("lines", 2, "text"), "", "lines[2].text", "bad_type"),
    (("visits", 0, "guided"), "yes", "visits[0].guided", "bad_type"),
    (("visits", 0, "due_in_days"), True, "visits[0].due_in_days", "bad_type"),
    (("visits", 0, "request"), "ann_ask", "visits[0].request", "bad_type"),
    (("visits", 1, "offers"), "mint", "visits[1].offers", "bad_type"),
    (("days", "played", 0, "day"), True, "days.played[0].day", "bad_type"),
    (("days", "played", 0, "ends_arc"), 1, "days.played[0].ends_arc", "bad_type"),
    (("days", "played", 0, "skip_line"), "", "days.played[0].skip_line", "bad_type"),
    (("days", "played", 0, "morning"), "ann_visit", "days.played[0].morning", "bad_type"),
    (("days", "unplaced", 0, "week"), True, "days.unplaced[0].week", "bad_type"),
]

BAD_VALUE: list[Case] = [
    (("villagers", 0, "role"), "boss", "villagers[0].role", "bad_value"),
    (("villagers", 0, "source"), "rumour", "villagers[0].source", "bad_value"),
    (("ingredients", 0, "from"), [], "ingredients[0].from", "bad_value"),
    (("ingredients", 1, "from", 0, "kind"), "buy", "ingredients[1].from[0].kind", "bad_value"),
    (("ingredients", 1, "on_hand"), -1, "ingredients[1].on_hand", "bad_value"),
    (("remedies", 0, "source"), "Bible", "remedies[0].source", "bad_value"),
    (("lines", 2, "mood"), "angry", "lines[2].mood", "bad_value"),
    (("lines", 0, "spans"), [], "lines[0].spans", "bad_value"),
    (("lines", 0, "spans", 1, "points_at"), [], "lines[0].spans[1].points_at", "bad_value"),
    (("lines", 0, "spans", 1, "points_at", 0, "kind"), "symptom", "lines[0].spans[1].points_at[0].kind", "bad_value"),
    (("lines", 0, "spans", 3, "cue"), "wave", "lines[0].spans[3].cue", "bad_value"),
    (("visits", 0, "kind"), "haggle", "visits[0].kind", "bad_value"),
    (("visits", 0, "request"), [], "visits[0].request", "bad_value"),
    (("visits", 0, "due_in_days"), 0, "visits[0].due_in_days", "bad_value"),
    (("visits", 0, "on_outcome"), {}, "visits[0].on_outcome", "bad_value"),
    (("visits", 0, "on_outcome", "o_tea", "meets"), "both", "visits[0].on_outcome.o_tea.meets", "bad_value"),
    (("visits", 1, "opening"), [], "visits[1].opening", "bad_value"),
    (("visits", 1, "offers"), [], "visits[1].offers", "bad_value"),
    (("visits", 1, "wants"), [], "visits[1].wants", "bad_value"),
    (("scenes", 0, "when"), {"beat": "b", "is": []}, "scenes[0].when.is", "bad_value"),
    (("days", "played", 0, "day"), 0, "days.played[0].day", "bad_value"),
    (("days", "unplaced", 0, "week"), 0, "days.unplaced[0].week", "bad_value"),
]
ALL = MISSING + UNKNOWN + BAD_TYPE + BAD_VALUE


def label(case: Case) -> str:
    return f"{case[3]}:{case[2]}"


def refused(d: Data) -> ContentFormatError:
    with pytest.raises(ContentFormatError) as caught:
        content(d)
    return caught.value


def test_the_planted_data_is_valid_before_any_fault() -> None:
    content(data())


@pytest.mark.parametrize("case", ALL, ids=label)
def test_a_fault_is_refused_at_its_path_with_its_reason(case: Case) -> None:
    path, value, where, reason = case
    error = refused(put(data(), path, value))
    assert (error.where, error.reason) == (where, reason)
