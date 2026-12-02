"""Replay equals live play: a save is its seed plus its accepted commands, and a snapshot of any state on the way plus
the commands after it."""
import json

import pytest

from gotobeds_app import engine
from gotobeds_app.engine import EndSlot, Refused, Wait, state_from_wire, state_to_wire
from tests.engine_contract.plain import WORLD, apply, new_game, replay
from tests.engine_contract.gen import SEEDS, play_live, random_commands


@pytest.mark.parametrize("n", range(200))
def test_replay_of_accepted_commands_equals_live_state(n: int) -> None:
    seed = SEEDS[n % len(SEEDS)]
    run = play_live(seed, random_commands(n, 1 + n % 40))
    assert replay(seed, run.accepted) == run.final


@pytest.mark.parametrize("n", range(30))
def test_every_prefix_replays_to_the_state_live_play_had_there(n: int) -> None:
    seed = SEEDS[n % len(SEEDS)]
    run = play_live(seed, random_commands(1000 + n, 25))
    for k, state in enumerate(run.states):
        assert replay(seed, run.accepted[:k]) == state


def test_replay_of_nothing_is_the_new_game() -> None:
    for seed in SEEDS:
        assert replay(seed, []) == new_game(seed)


def test_replay_accepts_any_iterable() -> None:
    run = play_live(5, random_commands(77, 30))
    assert replay(5, iter(run.accepted)) == run.final
    assert replay(5, tuple(run.accepted)) == run.final


def test_replay_is_repeatable() -> None:
    run = play_live(9, random_commands(78, 30))
    assert replay(9, run.accepted) == replay(9, run.accepted)


def test_replay_refuses_a_log_holding_a_refused_command() -> None:
    with pytest.raises(Refused) as caught:
        replay(3, [Wait(0)])
    assert caught.value.reason == "bad_hours"
    with pytest.raises(Refused) as caught:
        replay(3, [EndSlot(), Wait(1), Wait(99)])
    assert caught.value.reason == "not_enough_hours"


def test_replay_equals_applying_one_by_one() -> None:
    commands = [Wait(1), EndSlot(), EndSlot(), EndSlot(), Wait(2)]
    state = new_game(11)
    for command in commands:
        state = apply(state, command)
    assert replay(11, commands) == state


def test_seed_is_kept_and_different_seeds_are_different_games() -> None:
    assert [new_game(s).seed for s in SEEDS] == list(SEEDS)
    assert len({new_game(s) for s in SEEDS}) == len(SEEDS)


@pytest.mark.parametrize("n", range(20))
def test_every_state_survives_its_stored_form_and_resumes_replay(n: int) -> None:
    seed = SEEDS[n % len(SEEDS)]
    run = play_live(seed, random_commands(2000 + n, 25))
    for k, state in enumerate(run.states):
        stored = json.loads(json.dumps(state_to_wire(state)))
        assert state_from_wire(stored) == state
        assert engine.replay(seed, run.accepted[k:], WORLD, start=state_from_wire(stored)) == run.final


@pytest.mark.parametrize("change", [{"day": True}, {"day": "3"}, {"slot": "dusk"}, {"ledger": {}}, {"extra": 1}])
def test_a_stored_state_of_another_shape_is_refused(change: dict[str, object]) -> None:
    stored = state_to_wire(new_game(SEEDS[0])) | change
    with pytest.raises(ValueError):
        state_from_wire(stored)
