"""Costs (docs/decisions.md, "What the workings cost, and why each cost bites"): the k-th keeping costs k + 2 years, a
renewal counts as one, and the working that brings the years to 45 is done that night, the walk into the marsh at the
next dawn (the ending: `tests/ending_contract/test_walk.py`)."""
from dataclasses import replace

from gotobeds_app.engine import State, keeping_price, new_game, takes_last_years, walk_day, years_spent
from tests.back_room_contract.build import world


def paid(k: int) -> State:
    return replace(new_game(1, world()), workings=((1, "keeping"),) * k)


def test_the_kth_keeping_costs_k_plus_two_years() -> None:
    assert [keeping_price(paid(k)) for k in range(5)] == [3, 4, 5, 6, 7]


def test_years_spent_add_up_each_price_paid() -> None:
    running = 0
    for k in range(10):
        assert years_spent(paid(k)) == running
        running += keeping_price(paid(k))


def test_the_walk_is_the_dawn_after_the_night_of_the_keeping_that_reaches_45_years() -> None:
    assert (years_spent(paid(7)), walk_day(paid(7))) == (42, None)
    assert (years_spent(paid(8)), walk_day(paid(8))) == (52, 2)
    assert walk_day(replace(paid(8), workings=((3, "keeping"),) * 7 + ((9, "forgetting"), (12, "keeping")))) == 13


def test_only_the_working_that_reaches_45_years_says_it_takes_the_last_years() -> None:
    assert [takes_last_years(paid(k)) for k in (0, 6, 7, 8)] == [False, False, True, False]
