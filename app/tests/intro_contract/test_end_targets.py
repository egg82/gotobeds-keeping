"""End passes the slot whether it is done or not, and the two introduction steps about it keep their own targets
(`engine/counter/introduce.py`, `_uses`): an end from a done slot uses only the slot passing (`end_done_slot`), any
other end only End (`end_slot`). So a log holding either step's `introduce` after the other kind of end replays from the
seed without `already_introduced`."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Introduce, Make, Name, Next, Refused, Serve, World, counter, greyed, introduction_step, replay, slot_done
from gotobeds_app.engine.commands import Command
from tests.guided import FIRST
from tests.sim_contract.lib import library


def _morning_done() -> list[Command]:
    """Day 1's morning to its first done moment: Bryony served, her tea made, everyone after her let go, the wall's step read."""
    world = library().world()
    log: list[Command] = [Name("Tester", "she", True), Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"),
                          Make("sleep_tea", "bryony_gran_tired"), Next()]
    while counter(replay(1, log, world), world) is not None:
        log.append(Next())
    log.append(Introduce("wall_notes"))
    assert slot_done(replay(1, log, world), world)
    return log


MORNING_DONE = _morning_done()
LOGS = {
    "End from a done slot, then End's own introduce": [*MORNING_DONE, Introduce("slot_passes"), EndSlot(), Introduce("end")],
    "End early, then the slot passing's introduce": [Name("Tester", "she", True), FIRST, EndSlot(), Introduce("slot_passes")],
}


def _shared(world: World) -> World:
    """The world as it would be with both steps on End's one target: the slot passing pointed at `end_slot`."""
    steps = tuple(replace(s, points_at="end_slot") if s.id == "slot_passes" else s for s in world.content.introductions)
    return World(world.calendar, replace(world.content, introductions=steps), world.cases)


@pytest.mark.parametrize("log", LOGS.values(), ids=LOGS.keys())
def test_both_introductions_replay_after_either_kind_of_end(log: list[Command]):
    world = library().world()
    done = {i for i, *_ in replay(1, log, world).introduced}
    assert {"slot_passes", "end"} <= done


def test_end_stays_lit_once_the_slot_passing_has_pointed_at_it():
    """Day 1: End is lit on the done morning and ends it. In the afternoon the grimoire's step takes the quiet moment, so
    End's own step waits, and End, the only way on, must not go grey again."""
    world = library().world()
    log: list[Command] = [*MORNING_DONE, Introduce("slot_passes"), EndSlot(), Next(), Introduce("grimoire")]
    assert "end" in {g.id for g in greyed(replay(1, MORNING_DONE, world), world)}, "greyed until a step has pointed at it"
    state = replay(1, log, world)
    assert (state.day, state.slot.value, slot_done(state, world), introduction_step(state, world)) == (1, "afternoon", True, None)
    assert {g.id for g in greyed(state, world)} == {"back_room", "calendar", "window"}
    assert "end" not in {i for i, *_ in state.introduced}, "its own line is still to come"


def test_a_shared_target_would_refuse_a_logged_introduce():
    """The control: with the slot passing on End's own target, an early End uses it too, and its logged `introduce` is
    then refused on replay."""
    with pytest.raises(Refused, match="already_introduced"):
        replay(1, LOGS["End early, then the slot passing's introduce"], _shared(library().world()))
