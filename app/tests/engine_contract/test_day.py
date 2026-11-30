"""Slots and days: morning, afternoon, night, then the next day's morning, each slot beginning with its full hours."""
import pytest

from gotobeds_app.engine import SLOT_HOURS, Command, EndSlot, Slot, State, Wait
from tests.engine_contract.plain import apply, new_game
from tests.engine_contract.gen import SEEDS, play_live, random_commands

ORDER = [Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT]


def test_a_new_game_is_day_one_morning_with_its_full_hours() -> None:
    for seed in SEEDS:
        state = new_game(seed)
        assert (state.day, state.slot) == (1, Slot.MORNING)
        assert state.hours_left == SLOT_HOURS[Slot.MORNING]


def test_every_slot_has_some_hours() -> None:
    assert set(SLOT_HOURS) == set(ORDER)
    assert all(isinstance(h, int) and h >= 1 for h in SLOT_HOURS.values())


def test_end_slot_walks_the_slots_in_order_with_full_hours() -> None:
    state = new_game(1)
    for step in range(1, 13):
        state = apply(state, EndSlot())
        assert state.slot == ORDER[step % 3]
        assert state.hours_left == SLOT_HOURS[state.slot]
        assert state.day == 1 + step // 3


def test_end_slot_leaves_unspent_hours_behind() -> None:
    state = apply(new_game(1), Wait(1))
    assert apply(state, EndSlot()).hours_left == SLOT_HOURS[Slot.AFTERNOON]


def test_day_increments_only_after_night() -> None:
    state = new_game(1)
    state = apply(state, EndSlot())
    state = apply(state, EndSlot())
    assert (state.day, state.slot) == (1, Slot.NIGHT)
    state = apply(state, EndSlot())
    assert (state.day, state.slot) == (2, Slot.MORNING)


def test_a_wait_spends_exactly_its_hours_inside_the_slot() -> None:
    state = new_game(1)
    total = SLOT_HOURS[Slot.MORNING]
    assert total >= 2
    after = apply(state, Wait(1))
    assert (after.day, after.slot, after.hours_left) == (1, Slot.MORNING, total - 1)


def check_invariants(prev: State, command: Command, now: State) -> None:
    assert now.hours_left >= 0
    assert now.hours_left <= SLOT_HOURS[now.slot]
    assert now.turn == prev.turn + 1
    assert now.seed == prev.seed
    assert now.day >= prev.day
    if isinstance(command, EndSlot):
        assert now.hours_left == SLOT_HOURS[now.slot]
        assert now.slot == ORDER[(ORDER.index(prev.slot) + 1) % 3]
        assert now.day == prev.day + (1 if prev.slot == Slot.NIGHT else 0)
    else:
        assert isinstance(command, Wait)
        assert now.slot == prev.slot or now.hours_left == SLOT_HOURS[now.slot]
        if now.slot == prev.slot:
            assert now.day == prev.day
            assert now.hours_left == prev.hours_left - command.hours


@pytest.mark.parametrize("n", range(100))
def test_invariants_hold_over_random_play(n: int) -> None:
    run = play_live(SEEDS[n % len(SEEDS)], random_commands(9000 + n, 40))
    for prev, command, now in zip(run.states, run.accepted, run.states[1:]):
        check_invariants(prev, command, now)


@pytest.mark.parametrize("n", range(20))
def test_turn_counts_accepted_commands_only(n: int) -> None:
    run = play_live(n, random_commands(333 + n, 50))
    assert run.final.turn == new_game(n).turn + len(run.accepted)
    assert len(run.accepted) + len(run.refusals) == 50


def test_play_reaches_later_days() -> None:
    run = play_live(1, [EndSlot()] * 30)
    assert run.final.day == 11
