"""Walking into the marsh (docs/decisions/workings.md, "What the workings cost, and why each cost bites"; "The patron
who trusts you most picks the ending"): the working that brings the years to the limit is done that night, the walk is
the ending fixed at the next dawn, and once any ending is fixed play is its own scenes only, with nothing else
changing."""
from dataclasses import replace

import pytest

from gotobeds_app.api.back_room_views import wall_view
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.wall.ledger import ledger_view
from gotobeds_app.api.views.blank_list import blank_list_view
from gotobeds_app.api.views.front import shelves_view
from gotobeds_app.engine import (EndSlot, Hung, Next, Open, Reached, Refused, Renew, Slot, State, When, apply, counter, new_game,
                                 night_work, preview_end_slot, renewals, stay_up_offer, years_spent)
from gotobeds_app.engine.passing.reach import possible
from gotobeds_app.engine.standing.blank_list import entries
from tests.ending_contract.shipped_walk import shipped_world, walk

CROSSING_NIGHT = 30


def crossing() -> State:
    """Night 30 of a save whose eighth keeping, paid tonight, took its years past the limit."""
    w = shipped_world()
    workings = (*((d, "keeping") for d in range(2, 9)), (CROSSING_NIGHT, "keeping"))
    return replace(new_game(1, w), day=CROSSING_NIGHT, slot=Slot.NIGHT, hours_left=6, workings=workings)


def test_the_night_that_crosses_the_limit_ends_where_its_preview_says() -> None:
    w, state = shipped_world(), crossing()
    assert years_spent(state, w) > 45
    preview = preview_end_slot(state, w)
    after = apply(state, EndSlot(), w)
    assert (after.day, after.slot) == (preview.arrives.day, preview.next_slot) == (CROSSING_NIGHT + 1, Slot.MORNING)


def test_the_walk_is_the_ending_fixed_at_the_next_dawn() -> None:
    w = shipped_world()
    after = apply(crossing(), EndSlot(), w)
    assert after.ending is not None and after.ending.kind == "marsh"
    assert counter(after, w) == "marsh_dawn"


def frozen_night() -> State:
    """The ending day's night, with a commission due today and Kit's ring slack and due to give way, Sent home fixed,
    whose play runs on to the end of November (the walked save's own ending, The shop, is over by that night)."""
    fixed = walk()
    assert fixed.ending is not None
    return replace(fixed, ending=Reached("sent_home", "patron", "light", "bryony"), slot=Slot.NIGHT, hours_left=6, beat=0, ledger=(Open("bryony_gran_tired", fixed.day),),
                   wall=(Hung("kit", fixed.day - 3, ("bryony",)),))


def test_after_the_ending_a_dawn_lapses_nothing() -> None:
    w, state = shipped_world(), frozen_night()
    preview = preview_end_slot(state, w)
    after = apply(state, EndSlot(), w)
    assert preview.lapses == ()
    assert (after.ledger, after.wall) == (state.ledger, state.wall)


def test_after_the_ending_no_work_is_offered_or_accepted_and_no_deadline_is_shown() -> None:
    w, state = shipped_world(), frozen_night()
    assert (renewals(state, w), night_work(state, w), stay_up_offer(state, w)) == ((), (), None)
    with pytest.raises(Refused) as refused:
        apply(state, Renew("kit"), w)
    assert refused.value.reason == "ending_reached"
    assert ledger_view(state, w) == [] and shelves_view(state, w.content) == []
    assert [(r.due, r.holds_through, r.is_due, r.renewal) for r in wall_view(state, w)] == [(None, None, False, None)]


def test_the_marsh_scene_shows_the_names_on_ebba_s_list_as_her_notes_do() -> None:
    w = shipped_world()
    name = entries(w)[0]
    state = apply(replace(crossing(), learned=((name.id, 20),)), EndSlot(), w)
    first = counter_view(state, w)
    assert first is not None and first.beat == "marsh_dawn" and first.blank_list is None
    while counter(state, w) not in ("marsh_list", None):
        state = apply(state, Next(), w)
    view = counter_view(state, w)
    assert view is not None and view.beat == "marsh_list" and view.blank_list is not None
    assert view.blank_list == blank_list_view(state, w, True)
    assert [ln.name for ln in view.blank_list.lines if ln.name is not None] == [name.text]


def test_after_the_ending_every_reach_bound_is_what_is_already_recorded() -> None:
    w, ended = shipped_world(), frozen_night()
    before = replace(ended, ending=None)
    for when in (When("bryony_gran_tired", ("bryony_sleep_tea",)), When(None, ("wary",), trust="bryony"),
                 When("nine_dusk", ("seen",))):
        assert possible(before, w, when) and not possible(ended, w, when), when
    assert possible(ended, w, When(None, ("even",), trust="bryony")), "what stands now still holds"
