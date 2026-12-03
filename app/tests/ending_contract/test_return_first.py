"""A return scene queued for the morning an ending is reached plays before the ending is fixed (docs/decisions.md, "A
return queued for the ending morning plays first"): its hand-over is made while the save can still change, and the ending
fixed is the one picked from the save after it."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Open, Slot, State, apply, counter, ending
from gotobeds_app.sim.story.endings import check_ending
from tests.ending_contract.shipped_walk import shipped_world, walk
from tests.ending_contract.test_walk import crossing

RETURN = "abner_back_for_angelica"
SET_ASIDE = Open("abner_maud_dropsy", 999, owes="angelica_draught", outcome="abner_angelica", set_aside=True)


def _morning_of_the_walk() -> State:
    """The first morning after the night that took the last years, Abner's angelica set aside for him."""
    return apply(replace(crossing(), ledger=(SET_ASIDE,)), EndSlot(), shipped_world())


def _morning_of_the_ending_day() -> State:
    """The ending day's morning on a save that works no night, Abner's angelica set aside for him."""
    w = shipped_world()
    state = walk(until=w.content.endings.day - 1)
    while not (state.day == w.content.endings.day - 1 and state.slot is Slot.NIGHT):
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    while counter(state, w) is not None:
        state = apply(state, Next(), w)
    return apply(replace(state, ledger=(SET_ASIDE,)), EndSlot(), w)


@pytest.mark.xfail(strict=True, reason="#487: the ending is fixed at dawn, before the queued return plays")
@pytest.mark.parametrize(("morning", "kind"), [(_morning_of_the_walk, "marsh"), (_morning_of_the_ending_day, "shop")])
def test_a_queued_return_plays_before_the_ending_is_fixed(morning, kind) -> None:
    w, state = shipped_world(), morning()
    assert counter(state, w) == RETURN and state.ending is None
    after = apply(state, Next(), w)
    assert after.ledger == () and after.ending is not None and after.ending.kind == kind
    assert after.ending == ending(replace(after, ending=None), w), "the ending is the one the save picks after the return"
    assert not check_ending(state, after, w)
    assert counter(after, w) is not None, "the ending's own scenes come next"
