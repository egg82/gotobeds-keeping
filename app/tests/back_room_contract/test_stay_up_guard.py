"""The stay-up guard (`back_room/stay_up.py`, #974): staying up is offered only on a night with work a stay-up leaves doable
once its hours are bought, and a stay-up rules a releasing out, so a releasing is not that work (playtest 6, day 177:
forgetting done, only a releasing left, and the night's sleep was lost for nothing)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import NIGHT_WORK_HOURS, Serve, StayUp, apply, new_game, stay_up_offer
from tests.back_room_contract import test_release
from tests.back_room_contract.build import world as threading_world
from tests.visits_contract.build import refusal, to_slot


def _releasing_only(hours: int):
    w = test_release.world()
    return w, replace(test_release.owed(w), hours_left=hours)


@pytest.mark.parametrize("hours", [0, NIGHT_WORK_HOURS - 1, NIGHT_WORK_HOURS])
def test_a_night_with_only_a_releasing_left_refuses_staying_up(hours: int) -> None:
    w, night = _releasing_only(hours)
    assert refusal(night, StayUp(), w) == "no_work_tonight"
    assert stay_up_offer(night, w) is None


@pytest.mark.parametrize("hours", [0, NIGHT_WORK_HOURS - 1, NIGHT_WORK_HOURS])
def test_a_night_with_a_threading_left_offers_staying_up(hours: int) -> None:
    w = threading_world()
    night = replace(to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night"), hours_left=hours)
    offer = stay_up_offer(night, w)
    assert offer is not None and offer.refused is None
    assert apply(night, StayUp(), w).hours_left == hours + NIGHT_WORK_HOURS
