"""On an echo-pair morning the echo plays ahead of a call-back return scene in the same slot (docs/decisions/counter.md,
"A promised remedy is set aside, and collected"; docs/decisions/principles.md, "Every choice leaves a mark the player can
see or hear"): stepping into the break day (135) with Abner's anniversary visit settled and a remedy set aside for
Amos's visit brings the break echo and his return scene to the same morning, the echo first, and the week the
takes_all:random player then plays carries a mark. Built from seed 50's game on the afternoon before the break, where
that player's run stood before the herb shelf had a cap, not walked to: under the cap no seed's run has that afternoon."""
import random
from itertools import chain

from gotobeds_app.engine import EndSlot, SetAside, Slot, State, apply, new_game, preview_end_slot
from gotobeds_app.engine.state import Open, replace
from gotobeds_app.sim.players import every_command
from gotobeds_app.sim.players.declining import plain
from gotobeds_app.sim.players.imperfect import IMPERFECT
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.step import plain as attempt
from gotobeds_app.sim.story.echo_weeks import check_echo_weeks
from tests.sim_contract.lib import library

SEED, PLAYER = 50, "takes_all:random"
BREAK_DAY = 135
AFTER_WEEK = 142
ECHO = "echo_break_133b"
VISIT = "amos_ache_stiff_green"
RETURN = "amos_ache_stiff_green_calls_back"
REMEDY = "mustard_plaster"


def the_afternoon_before() -> State:
    """Seed 50's game on day 134's afternoon, Abner's anniversary visit declined, one mustard plaster on the shelf and a
    commission for Amos's visit owing it."""
    state = replace(new_game(SEED, library().world()), day=BREAK_DAY - 1, slot=Slot.AFTERNOON)
    return replace(state, results=(*state.results, ("abner_maud_yesterday", "declined")),
                   stock=tuple(sorted({**dict(state.stock), REMEDY: 1}.items())),
                   ledger=(*state.ledger, Open(VISIT, BREAK_DAY + 30, owes=REMEDY, outcome="gave_mustard")))


def test_the_echo_plays_ahead_of_the_return_and_the_week_carries_its_mark() -> None:
    lib = library()
    world = lib.world()
    state = apply(apply(the_afternoon_before(), SetAside(VISIT), world), EndSlot(), world)
    assert (state.day, state.slot) == (BREAK_DAY, Slot.MORNING)
    assert RETURN in state.next_up
    assert [a.beat for a in preview_end_slot(state, world).ahead][:2] == [ECHO, RETURN]
    readout, player, rng = Readout(), IMPERFECT[PLAYER], random.Random(f"{SEED}:{PLAYER}")
    readout.reach(state, world)
    while state.day < AFTER_WEEK:
        state = next(after for c in chain([player(state, lib, world, rng)], every_command(state, lib, world))
                     if (after := attempt(state, plain(c), world)[0]) is not None)
        readout.reach(state, world)
    assert check_echo_weeks(lib, readout, state) == []
