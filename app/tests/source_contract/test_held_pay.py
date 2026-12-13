"""A cart lot bought with no payment named never takes a herb an open promise needs (`supply/source.py`, `price`): the
engine does not break a promise on the player's behalf. Lettice's bundle binds one bog myrtle; owed on day 44 and due on
51, with that one myrtle held on the day 47 cart, the ginger lot's first held want is the myrtle."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Open, Refused, Slot, Source, State, apply, new_game

from tests.sim_contract.lib import library

SHIPPED = library().world()


def _owed() -> State:
    ledger = (Open("lettice_forget", 51, outcome="lettice_forget_owed", forgets="lettice_brother"),)
    state = replace(new_game(1, SHIPPED), day=47, slot=Slot.AFTERNOON, hours_left=4, ledger=ledger)
    return replace(state, stock=(("bog_myrtle", 1),))


@pytest.mark.xfail(strict=True, reason="#991 G2: the default payment takes the first held want")
def test_the_default_payment_refuses_rather_than_take_lettice_s_myrtle() -> None:
    assert SHIPPED.forgettings["lettice_brother"].binds == ("bog_myrtle",)
    with pytest.raises(Refused) as refused:
        apply(_owed(), Source("cart_ginger"), SHIPPED)
    assert refused.value.reason == "held_for_promise"
