"""A cart lot bought with no payment named never takes a herb an open promise needs (`supply/source.py`, `price`): the
engine does not break a promise on the player's behalf. Lettice's bundle binds a sage and a bog myrtle; owed on day 44 and due on
51, with only the myrtle held on the day 47 cart, the ginger lot's first held want is the myrtle."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Open, Refused, Slot, Source, State, apply, new_game

from tests.sim_contract.lib import library

SHIPPED = library().world()


def _owed(myrtle: int = 1, *stock: tuple[str, int]) -> State:
    ledger = (Open("lettice_forget", 51, outcome="lettice_forget_owed", forgets="lettice_brother"),)
    state = replace(new_game(1, SHIPPED), day=47, slot=Slot.AFTERNOON, hours_left=4, ledger=ledger)
    return replace(state, stock=(("bog_myrtle", myrtle), *stock))


def test_the_default_payment_refuses_rather_than_take_lettice_s_myrtle() -> None:
    assert SHIPPED.forgettings["lettice_brother"].binds == ("sage", "bog_myrtle")
    with pytest.raises(Refused) as refused:
        apply(_owed(), Source("cart_ginger"), SHIPPED)
    assert refused.value.reason == "held_for_promise"


def test_it_passes_over_sage_a_linctus_promise_needs_for_a_spare_myrtle() -> None:
    state = _owed(2, ("sage", 1))
    state = replace(state, ledger=(*state.ledger, Open("promise", 51, "linctus", "gave_linctus")))
    after = apply(state, Source("cart_ginger"), SHIPPED)
    assert (after.held("sage"), after.held("bog_myrtle")) == (1, 1)


def test_a_second_myrtle_is_not_held() -> None:
    after = apply(_owed(2), Source("cart_ginger"), SHIPPED)
    assert after.held("bog_myrtle") == 1


def test_the_player_may_name_the_myrtle() -> None:
    after = apply(_owed(), Source("cart_ginger", pays="bog_myrtle"), SHIPPED)
    assert after.held("bog_myrtle") == 0 and after.held("ginger") == 1


def test_with_nothing_held_it_is_still_not_in_stock() -> None:
    state = replace(_owed(), stock=())
    with pytest.raises(Refused) as refused:
        apply(state, Source("cart_ginger"), SHIPPED)
    assert refused.value.reason == "not_in_stock"
