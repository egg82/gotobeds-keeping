"""Costs (docs/decisions/workings.md, "What the workings cost, and why each cost bites"): the k-th keeping costs k + 2
years, a renewal counts as one, and the working that brings the years to 45 is done that night, the walk into the marsh
at the next dawn (the ending: `tests/ending_contract/test_walk.py`)."""
from dataclasses import replace

from gotobeds_app.engine import (ROOM_SHOWN, State, keeping_price, new_game, room_after_next, room_shown, takes_last_years,
                                 walk_day, years_after_next, years_spent)
from tests.back_room_contract.build import world


W = world()


def paid(k: int) -> State:
    return replace(new_game(1, W), workings=((1, "keeping"),) * k)


def test_the_kth_keeping_costs_k_plus_two_years() -> None:
    assert [keeping_price(paid(k)) for k in range(5)] == [3, 4, 5, 6, 7]


def test_years_spent_add_up_each_price_paid() -> None:
    running = 0
    for k in range(10):
        assert years_spent(paid(k), W) == running
        running += keeping_price(paid(k))


def test_the_walk_is_the_dawn_after_the_night_of_the_keeping_that_reaches_45_years() -> None:
    assert (years_spent(paid(7), W), walk_day(paid(7), W)) == (42, None)
    assert (years_spent(paid(8), W), walk_day(paid(8), W)) == (52, 2)
    assert walk_day(replace(paid(8), workings=((3, "keeping"),) * 7 + ((9, "forgetting"), (12, "keeping"))), W) == 13


def test_only_the_working_that_reaches_45_years_says_it_takes_the_last_years() -> None:
    assert [takes_last_years(paid(k), W) for k in (0, 6, 7, 8)] == [False, False, True, False]


def test_each_price_says_the_years_it_leaves_and_how_many_more_fit_before_the_one_that_takes_the_last() -> None:
    assert [years_after_next(paid(k), W) for k in (0, 5, 6, 7)] == [3, 33, 42, 52]
    assert [room_after_next(paid(k), W) for k in range(9)] == [6, 5, 4, 3, 2, 1, 0, None, None]


def test_the_room_is_said_only_once_few_are_left() -> None:
    assert ROOM_SHOWN == 2
    assert [room_shown(paid(k), W) for k in range(9)] == [None, None, None, None, 2, 1, 0, None, None]
