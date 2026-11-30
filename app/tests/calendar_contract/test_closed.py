"""Closed slots: a slot the calendar closes has 0 hours, a Wait there is refused, and EndSlot passes through it."""
import dataclasses
import random

import pytest

from gotobeds_app.engine import (
    Calendar,
    Command,
    EndSlot,
    Refused,
    SLOT_HOURS,
    Slot,
    State,
    Wait,
    World,
    apply,
    calendar_from_data,
    new_game,
)
from tests.calendar_contract import oracle
from tests.calendar_contract.build import Data, cal, event, gen_command, gen_data, play

DAY1 = {"dates": ["2000-01-01"]}
DAY2 = {"dates": ["2000-01-02"]}
ORDER = [Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT]


def closing(when: Data, *slots: str) -> Calendar:
    return cal("2000-01-01", events=[event("shut", when, closes=list(slots))])


def reason(state: State, command: Command, calendar: Calendar) -> str:
    with pytest.raises(Refused) as caught:
        apply(state, command, World(calendar))
    return caught.value.reason


def test_an_open_calendar_starts_day_one_with_the_full_morning() -> None:
    state = new_game(1, World(cal()))
    assert (state.day, state.slot, state.hours_left, state.turn) == (1, Slot.MORNING, SLOT_HOURS[Slot.MORNING], 0)


def test_a_closed_slot_on_day_one_starts_with_0_hours() -> None:
    state = new_game(1, World(closing(DAY1, "morning")))
    assert (state.day, state.slot, state.hours_left) == (1, Slot.MORNING, 0)


def test_a_slot_closed_on_day_one_does_not_close_the_morning() -> None:
    assert new_game(1, World(closing(DAY1, "afternoon", "night"))).hours_left == SLOT_HOURS[Slot.MORNING]


@pytest.mark.parametrize("hours", [1, 2, 4, 99])
def test_wait_in_a_closed_slot_is_slot_closed(hours: int) -> None:
    calendar = closing(DAY1, "morning")
    assert reason(new_game(1, World(calendar)), Wait(hours), calendar) == "slot_closed"


@pytest.mark.parametrize("hours", [0, -1, -50])
def test_bad_hours_is_checked_before_slot_closed(hours: int) -> None:
    calendar = closing(DAY1, "morning")
    assert reason(new_game(1, World(calendar)), Wait(hours), calendar) == "bad_hours"


def test_slot_closed_is_checked_before_not_enough_hours() -> None:
    calendar = closing(DAY1, "morning")
    state = new_game(1, World(calendar))
    assert reason(state, Wait(SLOT_HOURS[Slot.MORNING] + 5), calendar) == "slot_closed"


def test_an_open_slot_with_too_few_hours_is_not_enough_hours_not_slot_closed() -> None:
    calendar = cal()
    state = new_game(1, World(calendar))
    assert reason(state, Wait(state.hours_left + 1), calendar) == "not_enough_hours"
    spent = apply(state, Wait(state.hours_left), World(calendar))
    assert (spent.slot, spent.hours_left) == (Slot.MORNING, 0)
    assert reason(spent, Wait(1), calendar) == "not_enough_hours"


def test_a_refused_wait_leaves_the_state_as_it_was() -> None:
    calendar = closing(DAY1, "morning")
    state = new_game(3, World(calendar))
    before = dataclasses.replace(state)
    for hours in (0, 1, 9):
        reason(state, Wait(hours), calendar)
        assert state == before and repr(state) == repr(before)


def test_end_slot_passes_a_closed_slot() -> None:
    calendar = closing(DAY1, "morning")
    state = new_game(1, World(calendar))
    after = apply(state, EndSlot(), World(calendar))
    assert (after.day, after.slot, after.hours_left, after.turn) == (1, Slot.AFTERNOON, SLOT_HOURS[Slot.AFTERNOON], 1)


@pytest.mark.parametrize("slot", ORDER)
def test_entering_a_closed_slot_gives_it_0_hours_and_the_next_slot_its_full_hours(slot: Slot) -> None:
    calendar = closing(DAY1, slot.value)
    state = new_game(1, World(calendar))
    while state.slot is not slot:
        assert state.hours_left == SLOT_HOURS[state.slot]
        state = apply(state, EndSlot(), World(calendar))
    assert (state.day, state.hours_left) == (1, 0)
    nxt = apply(state, EndSlot(), World(calendar))
    assert nxt.hours_left == SLOT_HOURS[nxt.slot]
    assert nxt.day == (2 if slot is Slot.NIGHT else 1)


def test_closing_applies_to_that_day_only() -> None:
    calendar = closing(DAY2, "morning")
    state = new_game(1, World(calendar))
    assert state.hours_left == SLOT_HOURS[Slot.MORNING]
    for _ in range(3):
        state = apply(state, EndSlot(), World(calendar))
    assert (state.day, state.slot, state.hours_left) == (2, Slot.MORNING, 0)
    for _ in range(3):
        state = apply(state, EndSlot(), World(calendar))
    assert (state.day, state.slot, state.hours_left) == (3, Slot.MORNING, SLOT_HOURS[Slot.MORNING])


def test_a_day_with_every_slot_closed_can_be_walked_through_with_end_slot() -> None:
    calendar = closing(DAY1, "morning", "afternoon", "night")
    state = new_game(1, World(calendar))
    seen = [(state.slot, state.hours_left)]
    for _ in range(3):
        assert reason(state, Wait(1), calendar) == "slot_closed"
        state = apply(state, EndSlot(), World(calendar))
        seen.append((state.slot, state.hours_left))
    assert seen == [(Slot.MORNING, 0), (Slot.AFTERNOON, 0), (Slot.NIGHT, 0), (Slot.MORNING, SLOT_HOURS[Slot.MORNING])]
    assert state.day == 2 and state.turn == 3


def test_spending_the_last_hour_does_not_end_the_slot() -> None:
    calendar = cal()
    state = apply(new_game(1, World(calendar)), Wait(SLOT_HOURS[Slot.MORNING]), World(calendar))
    assert (state.day, state.slot, state.hours_left) == (1, Slot.MORNING, 0)


@pytest.mark.parametrize("seed", range(80))
def test_every_command_follows_the_rules_over_generated_calendars(seed: int) -> None:
    """Waits and slot changes on random calendars: the refusal code, the hours on entering and the turn."""
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    rng = random.Random(seed)
    commands = [gen_command(rng, []) for _ in range(120)]
    for before, command, after in play(seed, calendar, commands):
        closed = oracle.facts(data, before.day).closed
        if isinstance(command, Wait):
            expected = ("bad_hours" if command.hours < 1 else "slot_closed" if before.slot in closed
                        else "not_enough_hours" if command.hours > before.hours_left else None)
            if expected:
                assert after == expected
            else:
                assert isinstance(after, State)
                assert dataclasses.replace(before, hours_left=before.hours_left - command.hours, turn=before.turn + 1) == after
        elif isinstance(command, EndSlot):
            assert isinstance(after, State)
            slot = ORDER[(ORDER.index(before.slot) + 1) % 3]
            day = before.day + (1 if before.slot is Slot.NIGHT else 0)
            assert (after.day, after.slot, after.turn) == (day, slot, before.turn + 1)
            assert after.hours_left == oracle.entering_hours(data, day, slot)
