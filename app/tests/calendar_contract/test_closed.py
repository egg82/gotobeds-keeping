"""Closed slots: a slot the calendar closes has 0 hours, a Wait there is refused, and EndSlot passes through it."""
import dataclasses
import random

import pytest

from gotobeds_app.engine import Calendar, EndSlot, SLOT_HOURS, Slot, State, Wait, World, calendar_from_data, new_game
from tests.calendar_contract import oracle
from tests.calendar_contract.build import Data, cal, event, gen_command, gen_data, play

DAY1 = {"dates": ["2000-01-01"]}
ORDER = [Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT]


def closing(when: Data, *slots: str) -> Calendar:
    return cal("2000-01-01", events=[event("shut", when, closes=list(slots))])


def test_a_closed_slot_on_day_one_starts_with_0_hours() -> None:
    state = new_game(1, World(closing(DAY1, "morning")))
    assert (state.day, state.slot, state.hours_left) == (1, Slot.MORNING, 0)


def test_a_slot_closed_on_day_one_does_not_close_the_morning() -> None:
    assert new_game(1, World(closing(DAY1, "afternoon", "night"))).hours_left == SLOT_HOURS[Slot.MORNING]


@pytest.mark.parametrize("seed", range(20))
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
