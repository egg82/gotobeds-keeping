"""A player's choice kept for the state asked about last (the working player's plan, the steered player's aim) is the
choice that state gives worked out afresh: a run asks each state once per retry, and the next state must never get the
last one's. Each state is asked in run order, twice over as a step's retries ask, and in reverse, where every ask is a
state other than the one before; a choice kept from another state would make them disagree, or all the same."""
import random
from collections.abc import Iterable

from gotobeds_app.engine import Command, Serve, State, apply, new_game
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import steered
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


def _agree(player: Player, states: list[State]) -> None:
    n = len(states)
    forward = _asked(player, states, range(n))
    twice = _asked(player, states, (i for i in range(n) for _ in (0, 1)))
    backward = _asked(player, states, reversed(range(n)))
    assert len(set(forward.values())) > 1  # the control: a choice kept from one state for the rest would be seen
    assert forward == twice == backward


def test_the_working_player_chooses_from_each_state_in_turn() -> None:
    _agree(_working(NOBODY), _states())


def test_the_steered_player_aims_from_each_state_in_turn() -> None:
    states = _states()
    visit = next(b for b, _ in states[-1].results if b in library().content.visit_by_id)
    aims = ((visit, "left"),)
    fresh = {i: steered(aims)(s, library(), WORLD, random.Random(7)) for i, s in enumerate(states)}
    unaimed = _asked(_working(NOBODY), states, range(len(states)))
    assert fresh != unaimed  # the control: the aim moves the choice somewhere, so a kept aim would be seen
    kept = steered(aims)
    for order in (range(len(states)), reversed(range(len(states)))):
        assert _asked(kept, states, order) == fresh


def test_the_same_state_with_another_avoid_list_gets_its_own_choice() -> None:
    states = _states()
    asked = _asked(_working(NOBODY), states, range(len(states)))
    i, served = next((i, c) for i, c in asked.items() if isinstance(c, Serve) and not WORLD.content.visit_by_id[c.visit].guided)
    [first] = _asked(_working(NOBODY), states, [i]).values()
    [other] = _asked(_working(frozenset({served.visit})), states, [i]).values()  # the same state as the ask before
    [again] = _asked(_working(NOBODY), states, [i]).values()
    assert first == again == served and other != served  # a choice kept whatever the avoid list would hand back `served`
