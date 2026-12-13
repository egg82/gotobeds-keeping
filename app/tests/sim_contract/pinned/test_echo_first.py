"""On an echo-pair morning the echo plays ahead of a call-back return scene in the same slot (docs/decisions/counter.md,
"A promised remedy is set aside, and collected"; docs/decisions/principles.md, "Every choice leaves a mark the player can
see or hear"): seed 109's skips_bed:random run reaches the break echo on day 135, and its week carries a mark. The run
holds no remedy set aside on that morning, so a commission for Amos's visit is opened before it, which keeps the days up
to it played, and a remedy is set aside for it on the night before, which brings his return scene to the same morning."""
from gotobeds_app.engine import EndSlot, SetAside, Slot, apply, new_game, preview_end_slot
from gotobeds_app.engine.state import Open, replace
from gotobeds_app.sim import play
from gotobeds_app.sim.players.imperfect import IMPERFECT
from gotobeds_app.sim.story.echo_weeks import check_echo_weeks
from tests.sim_contract.lib import library

SEED, PLAYER = 109, "skips_bed:random"
BREAK_DAY = 135
AFTER_WEEK = 142
VISIT = "amos_ache_stiff_green"
RETURN = "amos_ache_stiff_green_calls_back"


def test_the_echo_plays_ahead_of_the_return_and_the_week_carries_its_mark() -> None:
    lib = library()
    world = lib.world()
    run = play(lib, SEED, PLAYER, AFTER_WEEK, using=IMPERFECT[PLAYER], checked=False)
    states = [new_game(SEED, world)]
    for command in run.log:
        states.append(apply(states[-1], command, world))
    step = next(i for i, s in enumerate(states) if (s.day, s.slot) == (BREAK_DAY, Slot.MORNING))
    owed = Open(VISIT, BREAK_DAY + 30, owes="mustard_plaster", outcome="gave_mustard")
    state = replace(states[step - 1], ledger=(*states[step - 1].ledger, owed))
    while (state.day, state.slot) != (BREAK_DAY - 1, Slot.NIGHT):
        state = apply(state, EndSlot(), world)
    state = apply(apply(state, SetAside(VISIT), world), EndSlot(), world)
    assert (state.day, state.slot) == (BREAK_DAY, Slot.MORNING)
    assert RETURN in state.next_up
    echo, then = [a.beat for a in preview_end_slot(state, world).ahead][:2]
    assert world.content.scene_by_id[echo].echo and echo in lib.content.played_by_day[BREAK_DAY].beats[Slot.MORNING]
    assert then == RETURN
    assert check_echo_weeks(lib, run.readout, run.state) == []
