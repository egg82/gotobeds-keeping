"""Where Ebba is at the close (docs/decisions/endings.md, "Endings read where Ebba stands"): in Honest prices she can never
come in, so its close puts her on the step, at every post, while every ending that brings her indoors keeps the lines
that have her at the counter. The calling's years are spent, so Honest prices and The broker skip the years-kept-back
line."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Reached, State, close_chosen, years_spent
from tests.ending_contract.shipped_walk import overriding, shipped_world, walk

POSTS = {"far": 0, "near": 3, "step": 8}
"""Forgettings bringing Ebba to each band of the post."""
INSIDE = {"nine_nights": "patron", "the_broker": "mix"}
"""The endings with the jar-carried scene and her indoors at the close that Honest prices shares a fiction with (Something
new skips the jar's scene)."""


def _at(ending: str, kind: str, colouring: str, post: str = "far", keepings: int = 0, offer: str = "abner_carried") -> State:
    state = walk()
    return replace(state, ending=Reached(ending, kind, colouring, None), results=overriding(state, (("abner_offer", offer),)),
                   workings=(*((d, "keeping") for d in range(1, keepings + 1)), *((d, "forgetting") for d in range(100, 100 + POSTS[post]))))


def _chosen(state: State, ending: str, prefix: str) -> list[str]:
    return [s for s in close_chosen(state, shipped_world(), ending) if s.startswith(prefix)]


@pytest.mark.parametrize(("post", "scene"), [("far", "close_abner_out"), ("near", "close_abner_out"), ("step", "close_abner_out_step")])
def test_the_jar_is_set_down_on_the_step_beside_her_in_honest_prices(post: str, scene: str) -> None:
    assert _chosen(_at("honest_prices", "patron", "light", post), "honest_prices", "close_abner") == [scene]


@pytest.mark.parametrize("ending", sorted(INSIDE))
@pytest.mark.parametrize(("post", "scene"), [("far", "close_abner_home"), ("near", "close_abner_home"), ("step", "close_abner_home_step")])
def test_the_jar_stays_on_the_counter_where_she_comes_in(ending: str, post: str, scene: str) -> None:
    assert _chosen(_at(ending, INSIDE[ending], "light", post), ending, "close_abner") == [scene]


@pytest.mark.parametrize("colouring", ["memories", "sleep", "light"])
def test_she_makes_room_on_the_step_where_the_years_spent_stand_in_the_third_band(colouring: str) -> None:
    assert years_spent(_at("honest_prices", "patron", colouring, keepings=3), shipped_world()) == 12
    assert _chosen(_at("honest_prices", "patron", colouring, keepings=3), "honest_prices", "close_years") == ["close_years_out_third"]
    for ending, kind in INSIDE.items():
        assert _chosen(_at(ending, kind, colouring, keepings=3), ending, "close_years") == ["close_years_home_third"]


@pytest.mark.parametrize(("ending", "kind"), [("honest_prices", "patron"), ("the_broker", "mix")])
def test_the_years_kept_back_are_not_claimed_where_the_calling_spent_them(ending: str, kind: str) -> None:
    for colouring in ("memories", "sleep", "light"):
        at_edge = _at(ending, kind, colouring, keepings=6)
        assert _chosen(at_edge, ending, "close_years") == ["close_years_home_plain"], "a years line still plays"


def test_the_years_kept_back_are_still_claimed_in_an_ending_that_spent_none_on_the_calling() -> None:
    assert _chosen(_at("nine_nights", "patron", "sleep", keepings=6), "nine_nights", "close_years") == ["close_years_home_plain", "close_years_edge"]
