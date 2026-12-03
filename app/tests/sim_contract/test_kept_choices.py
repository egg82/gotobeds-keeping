"""A player's choice kept for the state asked about last (`players._plan`, the steered player's aim) is the choice that
state gives worked out afresh: a run asks each state once per retry, and the next state must never get the last one's."""
import random

from gotobeds_app.engine import State, apply, new_game
from gotobeds_app.sim import play
from gotobeds_app.sim import players
from gotobeds_app.sim.branches.steer import _first_aimed, steered

from tests.sim_contract.lib import library

NOBODY: frozenset[str] = frozenset()


def _states() -> list[State]:
    """Every state of a short diligent run, in order."""
    lib = library()
    world = lib.world()
    run = play(lib, 1, "diligent", 4, checked=False)
    states = [new_game(1, world)]
    for command in run.log:
        states.append(apply(states[-1], command, world))
    return states


def test_each_state_in_turn_gets_its_own_plan_not_the_one_before() -> None:
    lib, states = library(), _states()
    world = lib.world()
    fresh = [players._planned(s, lib, world, NOBODY, False) for s in states]
    assert len({repr(p) for p in fresh}) > 1  # the control: a plan kept from the state before would differ somewhere
    assert [players._plan(s, lib, world, NOBODY, False) for s in states] == fresh


def test_a_plan_kept_for_another_state_world_or_avoid_list_is_not_handed_back() -> None:
    lib, states = library(), _states()
    world = lib.world()
    first, later = states[0], states[-1]
    wrong = players._planned(first, lib, world, NOBODY, False)
    right = players._planned(later, lib, world, NOBODY, False)
    assert wrong != right  # the control: handing back the planted plan would be seen
    players._plans_of[:] = [(first, world, lib, {(NOBODY, False): wrong})]
    assert players._plan(later, lib, world, NOBODY, False) == right
    players._plans_of[:] = [(later, lib.world(), lib, {(NOBODY, False): wrong})]
    assert players._plan(later, lib, world, NOBODY, False) == right
    players._plans_of[:] = [(later, world, lib, {(frozenset({"elsewhere"}), False): wrong})]
    assert players._plan(later, lib, world, NOBODY, False) == right
    players._plans_of.clear()


def test_the_steered_player_aims_from_each_state_in_turn() -> None:
    lib, states = library(), _states()
    world = lib.world()
    visit = next(b for b, _ in states[-1].results if b in world.content.visit_by_id)
    aims = ((visit, "left"),)
    aimed = [_first_aimed(s, lib, world, aims) for s in states]
    assert len(set(aimed)) > 1  # the control: the aim moves somewhere along the run
    kept = steered(aims)
    for s in states:
        assert kept(s, lib, world, random.Random(7)) == steered(aims)(s, lib, world, random.Random(7))
