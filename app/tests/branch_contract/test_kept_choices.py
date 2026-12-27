"""A player's choice kept for the state asked about last (the working player's plan, the steered player's aim) is the
choice that state gives worked out afresh: a run asks each state once per retry, and the next state must never get the
last one's. Each state is asked in run order, twice over as a step's retries ask, and in reverse, where every ask is a
state other than the one before; a choice kept from another state would make them disagree, or all the same."""
import random
from collections.abc import Iterable

from gotobeds_app.engine import Command, Serve, State, apply, new_game
from gotobeds_app.sim import play
from gotobeds_app.sim.players import Player, working_player

from tests.sim_contract.lib import library

NOBODY: frozenset[str] = frozenset()
WORLD = library().world()
"""One world for every ask, as a run has: the choices are kept per state and world."""


def _states() -> list[State]:
    """Every state of a short diligent run, in order."""
    lib = library()
    run = play(lib, 1, "diligent", 4, checked=False)
    states = [new_game(1, WORLD)]
    for command in run.log:
        states.append(apply(states[-1], command, WORLD))
    return states


def _working(avoid: frozenset[str]) -> Player:
    return lambda state, lib, world, rng: working_player(state, lib, world, rng, obliging=False, avoid=avoid)


def _asked(player: Player, states: list[State], order: Iterable[int]) -> dict[int, Command]:
    return {i: player(states[i], library(), WORLD, random.Random(7)) for i in order}


def test_the_same_state_with_another_avoid_list_gets_its_own_choice() -> None:
    states = _states()
    asked = _asked(_working(NOBODY), states, range(len(states)))
    i, served = next((i, c) for i, c in asked.items() if isinstance(c, Serve) and not WORLD.content.visit_by_id[c.visit].guided)
    [first] = _asked(_working(NOBODY), states, [i]).values()
    [other] = _asked(_working(frozenset({served.visit})), states, [i]).values()  # the same state as the ask before
    [again] = _asked(_working(NOBODY), states, [i]).values()
    assert first == again == served and other != served  # a choice kept whatever the avoid list would hand back `served`
