"""Gaps the simulator's checks found in the engine: each asserts the wanted behaviour and is a strict xfail until the
engine is fixed, when it flips to a plain test."""

import pytest

from gotobeds_app.engine import apply, new_game, preview_wait, WaitFor
from gotobeds_app.sim.previews import check_wait
from tests.sim_contract.lib import day_one_world


@pytest.mark.xfail(strict=True, reason="preview_wait lists only commissions already open, not ones the beats it lets go open and lapse")
def test_a_wait_previews_the_commissions_its_let_go_beats_open_and_lapse():
    world = day_one_world()
    before = new_game(1, world)
    assert preview_wait(before, world, "lady_day").arrives.day > 13
    after = apply(before, WaitFor("lady_day"), world)
    assert check_wait(before, after, preview_wait(before, world, "lady_day"), world) == []
