"""Where the herbs sit on the hearth: the case format refuses a card out of the bundle or sharing ground with another, and
in every shipped case no thread runs through a card and no knot lands on one, at the phone's width and the desktop's
(`layout.WIDTHS`). Planted layouts show each check can fail."""
from typing import Any

import pytest

from gotobeds_app.minigames.forget import Case, CaseFormatError, case_from_data, layout
from tests.minigames.forget.sample import first_data


def moved(data: dict[str, Any], herb: str, x: float, y: float) -> dict[str, Any]:
    next(h for h in data["herbs"] if h["id"] == herb)["at"] = {"x": x, "y": y}
    return data


def refused(data: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    return e.value.where, e.value.reason


def blocked(case: Case, width: float) -> list[tuple[str, str]]:
    return layout.blocked({h.id: h.at for h in case.herbs}, [(t.id, *t.herbs) for t in case.ties], width)


@pytest.mark.parametrize(("x", "y"), [(5, 4), (95, 4), (50, 1), (-10, 16), (50, -2)])
def test_a_card_not_wholly_inside_the_bundle_is_refused(x: float, y: float) -> None:
    assert refused(moved(first_data(), "door", x, y)) == ("herbs[1].at", "out_of_range")


def test_two_cards_sharing_ground_are_refused() -> None:
    assert refused(moved(first_data(), "son", 50, 11)) == ("herbs[2].at", "overlap")
    assert case_from_data(moved(first_data(), "son", 50, 12)).herb("son").at == (50, 12)


def test_the_check_sees_a_thread_through_a_card() -> None:
    # The door-to-her-boy thread runs through the wedding sitting between them.
    data = moved(moved(moved(first_data(), "door", 18, 4), "wed", 50, 4), "son", 82, 4)
    case = case_from_data(data)
    assert ("door_son", "wed") in blocked(case, 28.0)


def test_the_check_sees_a_knot_on_a_card() -> None:
    # Two cards a hair apart leave no room at the thread's middle for the knot that cuts it.
    case = case_from_data(moved(moved(first_data(), "wed", 50, 13), "son", 84, 30))
    assert ("door_wed", "door") in blocked(case, 28.0) and ("door_wed", "wed") in blocked(case, 28.0)


def test_the_check_runs_at_each_width() -> None:
    # Cards 32.5% of the bundle apart leave the knot room on a desktop's 28 em and not on a phone's 27.4.
    case = case_from_data(moved(moved(moved(first_data(), "door", 30, 4), "wed", 62.5, 4), "son", 50, 16))
    assert blocked(case, layout.WIDTHS["desktop"]) == []
    assert blocked(case, layout.WIDTHS["phone"]) != []
