"""A command the rules cannot honour is refused with its reason code and leaves nothing changed."""
import dataclasses

import pytest

from gotobeds_app.engine import Refused, Wait
from tests.engine_contract.plain import apply, new_game
from tests.engine_contract.gen import SEEDS, play_live, random_commands


@pytest.mark.parametrize("n", range(20))
def test_refusals_in_live_play_leave_state_equal_and_untouched(n: int) -> None:
    seed = SEEDS[n % len(SEEDS)]
    run = play_live(seed, random_commands(5000 + n, 30))
    state = new_game(seed)
    for command in random_commands(5000 + n, 30):
        before = dataclasses.replace(state)
        before_repr = repr(state)
        try:
            state = apply(state, command)
        except Refused as refused:
            assert refused.reason in {"bad_hours", "not_enough_hours"}
            assert state == before
            assert repr(state) == before_repr
    assert state == run.final


def test_each_refusal_has_the_documented_reason_by_its_cause() -> None:
    run = play_live(4, random_commands(31, 200))
    assert run.refusals
    state = new_game(4)
    cursor = iter(random_commands(31, 200))
    for command in cursor:
        try:
            state = apply(state, command)
        except Refused as refused:
            assert isinstance(command, Wait)
            expected = "bad_hours" if command.hours < 1 else "not_enough_hours"
            assert refused.reason == expected
            assert command.hours < 1 or command.hours > state.hours_left


def test_random_play_meets_both_refusal_reasons() -> None:
    reasons = {why for n in range(20) for _, why in play_live(n, random_commands(n, 60)).refusals}
    assert reasons == {"bad_hours", "not_enough_hours"}
