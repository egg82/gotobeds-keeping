"""The first days played with the switch on (docs/decisions/teaching.md, "Every mechanic is pointed at once, the first time it
is needed"): no introduction comes while someone is at the counter, so none interrupts a visit or a guided First."""
import pytest

from gotobeds_app.engine import Introduce, apply, counter, new_game
from gotobeds_app.sim.branches.introduced import PLAYERS
from gotobeds_app.sim.run import play
from tests.sim_contract.lib import library

DAY_THREE = 3


@pytest.mark.parametrize("player", sorted(PLAYERS))
def test_no_step_of_the_first_days_arrives_at_a_visit(player: str):
    lib = library()
    world = lib.world()
    state, introduced = new_game(1, world), 0
    for command in play(lib, 1, player, DAY_THREE, using=PLAYERS[player], checked=False).log:
        if isinstance(command, Introduce):
            introduced += 1
            assert counter(state, world) is None, command
        state = apply(state, command, world)
    assert introduced
