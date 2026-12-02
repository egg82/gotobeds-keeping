"""check_content for recipes and owed outcomes: each documented problem is reported at its documented place, and a
sound set reports none."""
from typing import Any

from tests.content_contract import build as cb

Data = dict[str, Any]


def sound() -> Data:
    d = cb.data()
    d["recipes"] = [{"id": "r_mint", "inputs": {"mint": 2}, "hours": 1, "makes": "balm",
                     "known_from": {"day": 1, "slot": "morning"}, "source": "draft"}]
    return d


def found(d: Data) -> list[tuple[str, str]]:
    return [(where, reason) for where, reason, _ in cb.listing(d)]


def test_a_sound_set_with_a_recipe_has_no_problems() -> None:
    assert found(sound()) == []


def test_kept_input_with_unchanged_line_is_sound() -> None:
    d = sound()
    d["recipes"][0]["inputs"] = {"mint": 1, "fern": 1}
    d["recipes"][0]["unchanged"] = "shop_says"
    assert found(d) == []


def test_unknown_input_makes_and_unchanged_are_unknown_ids() -> None:
    d = sound()
    d["recipes"][0]["inputs"] = {"mint": 1, "nope": 1}
    assert found(d) == [("recipes[0].inputs.nope", "unknown_id")]
    d = sound()
    d["recipes"][0]["makes"] = "nope"
    assert found(d) == [("recipes[0].makes", "unknown_id")]
    d = sound()
    d["recipes"][0]["unchanged"] = "nope"
    assert found(d) == [("recipes[0].unchanged", "unknown_id")]


def test_makes_must_be_a_counter_remedy_not_an_ingredient() -> None:
    d = sound()
    d["recipes"][0]["makes"] = "mint"
    assert ("recipes[0].makes", "unknown_id") in found(d)


def test_a_recipe_input_must_be_an_ingredient_not_a_remedy() -> None:
    d = sound()
    d["recipes"][0]["inputs"] = {"balm": 1}
    assert ("recipes[0].inputs.balm", "unknown_id") in found(d)


def test_kept_input_without_unchanged_is_missing_unchanged() -> None:
    d = sound()
    d["recipes"][0]["inputs"] = {"mint": 1, "fern": 1}
    assert found(d) == [("recipes[0].unchanged", "missing_unchanged")]


def test_hands_over_unknown_remedy_and_promised_unknown_line() -> None:
    d = sound()
    d["visits"][0]["on_outcome"]["o_tea"]["hands_over"] = "nope"
    assert ("visits[0].on_outcome.o_tea.hands_over", "unknown_id") in found(d)
    d = sound()
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "hands_over"), "balm")
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "promised"), ["nope"])
    assert ("visits[0].on_outcome.o_tea.promised[0]", "unknown_id") in found(d)


def test_hands_over_with_a_counter_remedy_and_a_due_day_is_sound() -> None:
    d = cb.returning(sound())
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "hands_over"), "balm")
    assert found(d) == []


def test_hands_over_must_name_a_counter_remedy_not_an_ingredient() -> None:
    d = sound()
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "hands_over"), "mint")
    assert ("visits[0].on_outcome.o_tea.hands_over", "unknown_id") in found(d)


def test_hands_over_without_due_in_days_is_owes_without_due() -> None:
    d = sound()
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "hands_over"), "balm")
    cb.put(d, ("visits", 0, "due_in_days"), cb.GONE)
    assert found(cb.returning(d)) == [("visits[0].on_outcome.o_tea.hands_over", "owes_without_due")]


def test_promised_without_hands_over() -> None:
    d = sound()
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "promised"), ["shop_says"])
    assert ("visits[0].on_outcome.o_tea.promised", "promised_without_hands_over") in found(d)


def test_promised_with_hands_over_is_not_flagged() -> None:
    d = sound()
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "hands_over"), "balm")
    cb.put(d, ("visits", 0, "on_outcome", "o_tea", "promised"), ["shop_says"])
    assert all(reason != "promised_without_hands_over" for _, reason in found(d))
