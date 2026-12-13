"""On an echo-pair morning the echo plays ahead of a call-back return scene in the same slot (docs/decisions/counter.md,
"A promised remedy is set aside, and collected"; docs/decisions/principles.md, "Every choice leaves a mark the player can
see or hear"): seed 25's skips_bed:random run holds Amos's return and the break
echo on day 159, and its week carries a mark."""
from gotobeds_app.engine import Slot, apply, new_game, preview_end_slot
from gotobeds_app.sim import play
from gotobeds_app.sim.players.imperfect import IMPERFECT
from gotobeds_app.sim.story.echo_weeks import check_echo_weeks
from tests.sim_contract.lib import library

BREAK_DAY = 159
AFTER_WEEK = 166
ECHO = "echo_break_158b"
RETURN = "amos_ache_stiff_green_calls_back"


def test_the_echo_plays_ahead_of_the_return_and_the_week_carries_its_mark() -> None:
    lib = library()
    world = lib.world()
    run = play(lib, 25, "skips_bed:random", AFTER_WEEK, using=IMPERFECT["skips_bed:random"], checked=False)
    state = new_game(25, world)
    for command in run.log:
        if (state.day, state.slot) == (BREAK_DAY, Slot.MORNING):
            break
        state = apply(state, command, world)
    assert RETURN in state.next_up
    assert [a.beat for a in preview_end_slot(state, world).ahead][:2] == [ECHO, RETURN]
    assert check_echo_weeks(lib, run.readout, run.state) == []
