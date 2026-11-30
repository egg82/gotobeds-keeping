"""A command the rules cannot honour is refused with its reason code and leaves nothing changed."""
import dataclasses

import pytest

from gotobeds_app.engine import SLOT_HOURS, Command, EndSlot, Refused, Slot, State, Wait
from tests.engine_contract.plain import apply, new_game
from tests.engine_contract.gen import SEEDS, play_live, random_commands


def reason(state: State, command: Command) -> str:
    with pytest.raises(Refused) as caught:
        apply(state, command)
    return caught.value.reason


@pytest.mark.parametrize("hours", [0, -1, -4, -100])
def test_a_wait_of_less_than_one_hour_is_bad_hours(hours: int) -> None:
    assert reason(new_game(1), Wait(hours)) == "bad_hours"


@pytest.mark.parametrize("extra", [1, 2, 50])
def test_a_wait_past_the_hours_left_is_not_enough_hours(extra: int) -> None:
    state = new_game(1)
    assert reason(state, Wait(state.hours_left + extra)) == "not_enough_hours"


def test_a_wait_that_fits_is_accepted_for_every_hours_count() -> None:
    for hours in range(1, SLOT_HOURS[Slot.MORNING] + 1):
        after = apply(new_game(1), Wait(hours))
        assert after.turn == new_game(1).turn + 1


@pytest.mark.parametrize("n", range(120))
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


def test_a_refused_command_does_not_change_what_comes_next() -> None:
    clean = [Wait(1), EndSlot(), Wait(2)]
    noisy = [Wait(1), Wait(0), EndSlot(), Wait(77), Wait(2), Wait(-1)]
    with_noise = play_live(8, noisy)
    assert with_noise.accepted == clean
    assert with_noise.final == play_live(8, clean).final
    assert len(with_noise.refusals) == 3


def test_end_slot_is_always_accepted() -> None:
    state = new_game(2)
    for _ in range(10):
        state = apply(state, EndSlot())
    assert state.turn == new_game(2).turn + 10


def test_random_play_meets_both_refusal_reasons() -> None:
    reasons = {why for n in range(20) for _, why in play_live(n, random_commands(n, 60)).refusals}
    assert reasons == {"bad_hours", "not_enough_hours"}
