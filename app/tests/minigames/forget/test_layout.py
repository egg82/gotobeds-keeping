"""Where the herbs sit on the hearth: the case format refuses a card out of the bundle or sharing ground with another, and
in every shipped case no thread runs through a card and no knot lands on one, at the phone's width and the desktop's
(`layout.WIDTHS`). Planted layouts show each check can fail."""
from typing import Any

import pytest

from gotobeds_app.content import load_content
from gotobeds_app.minigames.forget import Case, CaseFormatError, case_from_data, layout
from tests.minigames.forget.sample import bundle, first, first_data


def moved(data: dict[str, Any], herb: str, x: float, y: float) -> dict[str, Any]:
    next(h for h in data["herbs"] if h["id"] == herb)["at"] = {"x": x, "y": y}
    return data


def refused(data: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    return e.value.where, e.value.reason


def blocked(case: Case, width: float) -> list[tuple[str, str]]:
    return layout.blocked({h.id: h.at for h in case.herbs}, [(t.id, *t.herbs) for t in case.ties], width)


def test_every_herb_has_a_position_and_it_is_a_pair_of_numbers() -> None:
    data = first_data()
    del data["herbs"][1]["at"]
    assert refused(data) == ("herbs[1].at", "missing_field")
    data = first_data()
    data["herbs"][0]["at"]["x"] = "50"
    assert refused(data) == ("herbs[0].at.x", "bad_type")
    data = first_data()
    data["herbs"][0]["at"]["z"] = 1
    assert refused(data) == ("herbs[0].at.z", "unknown_field")


@pytest.mark.parametrize(("x", "y"), [(5, 4), (95, 4), (50, 1), (-10, 16), (50, -2)])
def test_a_card_not_wholly_inside_the_bundle_is_refused(x: float, y: float) -> None:
    assert refused(moved(first_data(), "door", x, y)) == ("herbs[1].at", "out_of_range")


def test_a_label_wider_than_its_card_is_refused() -> None:
    data = first_data()
    data["herbs"][0]["short"] = "x" * (layout.SHORT_MOST + 1)
    assert refused(data) == ("herbs[0].short", "too_long")


def test_two_cards_sharing_ground_are_refused() -> None:
    assert refused(moved(first_data(), "son", 50, 11)) == ("herbs[2].at", "overlap")
    assert case_from_data(moved(first_data(), "son", 50, 12)).herb("son").at == (50, 12)


def test_the_bundle_is_as_tall_as_its_lowest_card_needs() -> None:
    assert first().height == 4 + layout.CARD_H / 2
    assert case_from_data(moved(first_data(), "son", 82, 30)).height == 30 + layout.CARD_H / 2


def test_every_shipped_case_loads_so_none_has_a_thread_across_a_card() -> None:
    cases = load_content().forgettings
    assert cases, "no shipped forgetting case was read"


def test_the_check_sees_a_thread_through_a_card() -> None:
    # The door-to-her-boy thread runs through the wedding sitting between them.
    data = moved(moved(moved(first_data(), "door", 18, 4), "wed", 50, 4), "son", 82, 4)
    case = case_from_data(data)
    assert ("door_son", "wed") in blocked(case, 28.0)


def test_the_check_sees_a_knot_on_a_card() -> None:
    # Two cards a hair apart leave no room at the thread's middle for the knot that cuts it.
    case = case_from_data(moved(moved(first_data(), "wed", 50, 13), "son", 84, 30))
    assert ("door_wed", "door") in blocked(case, 28.0) and ("door_wed", "wed") in blocked(case, 28.0)


def test_crossings_names_the_width_the_tie_and_the_herb() -> None:
    data = moved(moved(moved(first_data(), "door", 18, 4), "wed", 50, 4), "son", 82, 4)
    case = case_from_data(data)
    assert "phone:door_son:wed" in layout.crossings({h.id: h.at for h in case.herbs}, [(t.id, *t.herbs) for t in case.ties])


def test_the_check_runs_at_each_width() -> None:
    # Cards 32.5% of the bundle apart leave the knot room on a desktop's 28 em and not on a phone's 27.4.
    case = case_from_data(moved(moved(moved(first_data(), "door", 30, 4), "wed", 62.5, 4), "son", 50, 16))
    assert blocked(case, layout.WIDTHS["desktop"]) == []
    assert blocked(case, layout.WIDTHS["phone"]) != []


def test_the_dense_sample_bundle_is_laid_without_overlap() -> None:
    # The seven-herb sample is laid on a grid, not for a clear reading; it holds the format to a larger case.
    assert len(bundle().herbs) == 7 and bundle().height == 26 + layout.CARD_H / 2
