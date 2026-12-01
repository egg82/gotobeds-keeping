"""Costs (docs/decisions.md, "What the workings cost, and why each cost bites"): the k-th keeping costs k + 2 years, a
renewal counts as one, and at 45 years spent the shopkeeper walks into the marsh and nothing more can be done."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Refused, State, Wait, apply, keeping_price, new_game, walked_into_marsh, years_spent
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


def test_the_limit_is_crossed_by_the_keeping_that_reaches_45_years() -> None:
    assert (years_spent(paid(7)), walked_into_marsh(paid(7))) == (42, False)
    assert (years_spent(paid(8)), walked_into_marsh(paid(8))) == (52, True)
    assert not walked_into_marsh(paid(0))


@pytest.mark.parametrize("command", [EndSlot(), Next(), Wait(1)])
def test_once_walked_into_the_marsh_every_command_is_refused(command: EndSlot | Next | Wait) -> None:
    w = world()
    apply(paid(7), command, w)
    with pytest.raises(Refused) as e:
        apply(paid(8), command, w)
    assert e.value.reason == "walked_into_marsh"
