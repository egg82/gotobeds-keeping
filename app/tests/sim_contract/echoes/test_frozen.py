"""Once an ending is fixed no ordinary customer's pool echo plays (docs/decisions/endings.md, "Once an ending is fixed,
play is its own scenes"): a let-down whose window takes in the ending day shows nothing that morning, and the ending
freeze check passes on the command that follows."""

from dataclasses import replace

import pytest

from gotobeds_app.engine import Next, Reached, Slot, counter, new_game
from gotobeds_app.engine.slots import enter
from gotobeds_app.sim.step import attempt
from tests.sim_contract.lib import library

ENDING_DAY = 284
"""The day the shipped everyone-else ending is fixed on: the day after a let-down due on 283."""

LET_DOWNS = [("amos_hands_chapped_harvest", "let_go"), ("wilf_ache_stiff_harvest", "left")]


def _morning(let_down: tuple[str, str] | None):
    world = library().world()
    state = replace(new_game(5, world), ending=Reached("nine_nights", "single", "plain"))
    if let_down is not None:
        state = replace(state, let_down=((*let_down, ENDING_DAY - 1),))
    return enter(state, world, ENDING_DAY, Slot.MORNING), world


def test_a_morning_with_nothing_let_down_passes_the_freeze():
    state, world = _morning(None)
    assert counter(state, world) is None
    assert attempt(state, Next(), world)[1] == []


@pytest.mark.xfail(strict=True, reason="#1083: pool_state ignores the fixed ending")
@pytest.mark.parametrize("let_down", LET_DOWNS)
def test_no_pool_echo_comes_after_the_ending_is_fixed(let_down):
    state, world = _morning(let_down)
    assert counter(state, world) is None
    after, found = attempt(state, Next(), world)
    assert found == [] and after is not None and after.pool_echoes == ()
