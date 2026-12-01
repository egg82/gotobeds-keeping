"""Walking into the marsh (docs/decisions.md, "What the workings cost, and why each cost bites"; "The patron who trusts
you most picks the ending"): the working that brings the years to the limit is done that night, the walk is the ending
fixed at the next dawn, and once any ending is fixed play is its own scenes only, with nothing else changing."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Hung, Open, Slot, State, apply, counter, new_game, preview_end_slot, years_spent
from tests.ending_contract.shipped_walk import shipped_world, walk

CROSSING_NIGHT = 30


def crossing() -> State:
    """Night 30 of a save whose eighth keeping, paid tonight, took its years past the limit."""
    w = shipped_world()
    workings = (*((d, "keeping") for d in range(2, 9)), (CROSSING_NIGHT, "keeping"))
    return replace(new_game(1, w), day=CROSSING_NIGHT, slot=Slot.NIGHT, hours_left=6, workings=workings)


@pytest.mark.xfail(strict=True, reason="#217: the engine refuses the night's end its preview offers")
def test_the_night_that_crosses_the_limit_ends_where_its_preview_says() -> None:
    w, state = shipped_world(), crossing()
    assert years_spent(state) > 45
    preview = preview_end_slot(state, w)
    after = apply(state, EndSlot(), w)
    assert (after.day, after.slot) == (preview.arrives.day, preview.next_slot) == (CROSSING_NIGHT + 1, Slot.MORNING)


@pytest.mark.xfail(strict=True, reason="#217: the walk is not an ending yet")
def test_the_walk_is_the_ending_fixed_at_the_next_dawn() -> None:
    w = shipped_world()
    after = apply(crossing(), EndSlot(), w)
    assert after.ending is not None and after.ending.kind == "marsh"
    assert counter(after, w) == "marsh_dawn"


@pytest.mark.xfail(strict=True, reason="#217: a dawn after the ending still lapses commissions and gives rings way")
def test_after_the_ending_a_dawn_lapses_nothing() -> None:
    w, fixed = shipped_world(), walk()
    assert fixed.ending is not None
    state = replace(fixed, slot=Slot.NIGHT, hours_left=6, beat=0, ledger=(Open("bryony_gran_tired", fixed.day),),
                    wall=(Hung("kit", fixed.day - 3, ("bryony",)),))
    preview = preview_end_slot(state, w)
    after = apply(state, EndSlot(), w)
    assert preview.lapses == ()
    assert (after.ledger, after.wall) == (state.ledger, state.wall)
