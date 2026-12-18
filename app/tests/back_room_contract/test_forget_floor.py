"""The floor at acceptance (#1149): no herb promise is unkeepable from the moment it is accepted. A burning taken on
while the shop holds what its bundle binds is keepable, whatever the calendar brings; one taken on with none held and no
sourcing that brings it in its window is refused `not_sourced_in_time`. Pat's visit on day 1 owes a burning binding one
leaf, due in 2 days; leaf comes only from the `fri` cart (days 5 and 12), so nothing brings it in days 1-3."""
from typing import Any

import pytest

from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.engine import Serve, World, apply, content_from_data, new_game
from gotobeds_app.minigames.forget import case_from_data
from tests.back_room_contract.build import Case
from tests.minigames.forget.sample import bundle_data
from tests.visits_contract.build import calendar, refusal


def _bundle() -> HearthForgetting:
    data = bundle_data()
    data["herbs"] = [{**h, "ingredient": "leaf"} if h["id"] == "door" else h for h in data["herbs"]]
    return HearthForgetting(case_from_data(data))


def world(leaf: int) -> World:
    on = {"o_real": {"meets": "real_problem", "line": "l", "forgets": "bundle"}, "o_odd": {"meets": "neither", "line": "l"}}
    data: dict[str, Any] = {
        "villagers": [{"id": "pat", "name": "Pat", "role": "patron", "source": "draft"}],
        "ingredients": [{"id": "leaf", "name": "Leaf", "on_hand": leaf, "from": [{"kind": "event", "event": "fri"}], "source": "draft"}],
        "remedies": [], "recipes": [], "scenes": [], "rings": [],
        "sourcing": [{"id": "cart", "name": "Buy leaf", "from": {"kind": "event", "event": "fri"}, "hours": 1,
                      "brings": {"leaf": 1}, "source": "draft"}],
        "visits": [{"id": "v_pat", "villager": "pat", "kind": "diagnosis", "source": "draft", "case": "case",
                    "due_in_days": 2, "request": ["l"], "on_outcome": on}],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "text": "l", "source": "draft"}],
        "days": {"played": [{"day": 1, "morning": ["v_pat"], "afternoon": [], "night": [], "source": "draft"}], "unplaced": []},
    }
    return World(calendar(), content_from_data(data), {"case": Case()}, forgettings={"bundle": _bundle()})


def test_the_bundle_binds_one_leaf() -> None:
    assert world(0).forgettings["bundle"].binds == ("leaf",)


@pytest.mark.parametrize("leaf", [1, 2])
def test_a_burning_taken_on_with_its_plants_in_hand_is_accepted(leaf: int) -> None:
    w = world(leaf)
    after = apply(new_game(1, w), Serve("v_pat", "c1", "real"), w)
    assert [(o.visit, o.forgets, o.due) for o in after.ledger] == [("v_pat", "bundle", 3)]


def test_a_burning_taken_on_with_nothing_held_and_no_sourcing_in_its_window_is_refused() -> None:
    w = world(0)
    assert refusal(new_game(1, w), Serve("v_pat", "c1", "real"), w) == "not_sourced_in_time"
