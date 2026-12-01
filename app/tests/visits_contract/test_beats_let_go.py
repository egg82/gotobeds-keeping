"""EndSlot and WaitFor let every beat still ahead go as by Next, in order; WaitFor never passes a played day."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Open, Wait, WaitFor, apply, counter, preview_wait

from tests.visits_contract import build as b

MORNING_GONE = (("s_one", "seen"), ("t_one", "left"), ("d_free", "left"))


def test_end_slot_lets_every_beat_ahead_in_the_slot_go_in_order() -> None:
    w = b.standard()
    after = apply(b.start(w), EndSlot(), w)
    assert after.results == MORNING_GONE
    assert after.ledger == (Open("d_three", 4),)


def test_end_slot_enters_the_next_slot_with_its_beats_and_a_zero_count() -> None:
    w = b.standard()
    after = apply(b.start(w), EndSlot(), w)
    assert (after.day, after.slot, after.hours_left, after.beat) == (1, b.SLOT_OF["afternoon"], b.hours("afternoon"), 0)
    assert counter(after, w) == "d_one"
    assert after.turn == 1


def test_end_slot_lets_only_the_beats_still_ahead_go() -> None:
    w = b.standard()
    state = apply(apply(b.start(w), Next(), w), Next(), w)
    after = apply(state, EndSlot(), w)
    assert after.results == MORNING_GONE
    assert after.ledger == (Open("d_three", 4),)


@pytest.mark.parametrize("done", range(5))
def test_end_slot_is_the_same_as_next_until_empty_then_end_slot(done: int) -> None:
    w = b.standard()
    state = b.start(w)
    for _ in range(done):
        state = apply(state, Next(), w)
    manual = state
    while counter(manual, w) is not None:
        manual = apply(manual, Next(), w)
    manual = apply(manual, EndSlot(), w)
    after = apply(state, EndSlot(), w)
    assert (after.results, after.ledger, after.slot, after.beat, after.hours_left) == (
        manual.results, manual.ledger, manual.slot, manual.beat, manual.hours_left)


def test_end_slot_with_nothing_ahead_just_moves_on_and_is_never_refused() -> None:
    w = b.standard()
    state = b.to_slot(b.start(w), w, 2, "morning")
    after = apply(state, EndSlot(), w)
    assert after.results == state.results and after.slot == b.SLOT_OF["afternoon"]


def test_end_slot_from_a_closed_slot_lets_its_beats_go_too() -> None:
    w = b.standard()
    closed = apply(b.start(w), WaitFor("wed"), w)
    after = apply(closed, EndSlot(), w)
    assert after.results == closed.results + (("t_two", "left"),)
    assert after.ledger == closed.ledger + (Open("d_alt", 6),)
    assert after.slot == b.SLOT_OF["afternoon"]


def test_end_slot_at_night_lets_the_night_beats_go_and_enters_the_next_morning() -> None:
    w = b.standard()
    night = b.to_slot(b.start(w), w, 1, "night")
    after = apply(night, EndSlot(), w)
    assert after.results[-2:] == (("s_two", "seen"), ("t_two", "left"))
    assert (after.day, after.slot, after.beat, after.hours_left) == (2, b.SLOT_OF["morning"], 0, b.hours("morning"))


def test_wait_lets_nothing_go() -> None:
    w = b.standard()
    after = apply(b.start(w), Wait(3), w)
    assert (after.results, after.ledger, after.beat) == ((), (), 0)


def test_wait_for_lets_the_beats_ahead_today_go_in_slot_then_data_order() -> None:
    w = b.standard()
    after = apply(b.start(w), WaitFor("tue"), w)
    assert after.results == MORNING_GONE + (("s_two", "seen"), ("t_two", "left"))
    assert after.ledger == (Open("d_three", 4), Open("d_one", 2), Open("d_two", 3))


def test_wait_for_from_later_in_the_day_lets_only_what_is_still_ahead_go() -> None:
    w = b.standard()
    state = b.to_counter(b.to_slot(b.start(w), w, 1, "afternoon"), w, "d_two")
    before = state.results
    after = apply(state, WaitFor("tue"), w)
    assert after.results == before + (("s_two", "seen"), ("t_two", "left"))
    assert after.ledger == state.ledger + (Open("d_two", 3),)


def test_wait_for_enters_the_arrival_day_morning_with_a_zero_count() -> None:
    w = b.standard()
    after = apply(b.start(w), WaitFor("tue"), w)
    assert (after.day, after.slot, after.hours_left, after.beat, after.turn) == (2, b.SLOT_OF["morning"],
                                                                                 b.hours("morning"), 0, 1)


def test_wait_for_arriving_on_a_played_day_brings_its_beats_to_the_counter() -> None:
    w = b.standard()
    after = apply(b.start(w), WaitFor("wed"), w)
    assert (after.day, counter(after, w)) == (3, "t_two")


def test_the_due_of_a_commission_opened_by_wait_for_counts_from_today() -> None:
    w = b.world([(1, b.day_of(["d_two"]))])
    after = apply(b.start(w), WaitFor("tue"), w)
    assert after.ledger == (Open("d_two", 3),)


# played_day_between: a wait never passes a day the story fills.

def test_a_wait_over_a_played_day_is_refused_and_changes_nothing() -> None:
    w = b.standard()
    state = b.start(w)
    snapshot = repr(state)
    assert b.refusal(state, WaitFor("fri"), w) == "played_day_between"
    assert repr(state) == snapshot
    assert state.results == () and counter(state, w) == "d_three"


def test_a_wait_that_arrives_on_a_played_day_is_allowed() -> None:
    w = b.standard()
    assert apply(b.start(w), WaitFor("wed"), w).day == 3


def test_the_played_day_you_wait_from_is_not_between() -> None:
    w = b.standard()
    from_three = b.to_slot(b.start(w), w, 3, "afternoon")
    assert apply(from_three, WaitFor("fri"), w).day == 5


def test_only_a_day_strictly_between_today_and_arrival_blocks() -> None:
    w = b.world([(2, b.day_of(["s_one"]))])
    assert b.refusal(b.place(w, 1, "morning"), WaitFor("thu"), w) == "played_day_between"
    assert apply(b.place(w, 1, "morning"), WaitFor("tue"), w).day == 2
    assert apply(b.place(w, 2, "night"), WaitFor("thu"), w).day == 4


def test_a_played_day_after_the_arrival_does_not_block() -> None:
    w = b.world([(4, b.day_of(["s_two"])), (5, b.day_of(["s_one"]))])
    assert apply(b.place(w, 1, "morning"), WaitFor("thu"), w).day == 4


def test_the_calendars_refusals_come_before_played_day_between() -> None:
    w = b.standard()
    assert b.refusal(b.start(w), WaitFor("nobody"), w) == "unknown_target"
    assert b.refusal(b.start(w), WaitFor("ghost"), w) == "no_such_day"


def test_a_refused_wait_lets_no_beat_go() -> None:
    w = b.standard()
    state = apply(b.start(w), Next(), w)
    assert b.refusal(state, WaitFor("fri"), w) == "played_day_between"
    assert (state.results, state.ledger, state.beat) == ((), (Open("d_three", 4),), 1)


def test_preview_refuses_a_wait_over_a_played_day_as_apply_does() -> None:
    w = b.standard()
    state = b.start(w)
    with pytest.raises(Exception) as caught:
        preview_wait(state, w, "fri")
    assert getattr(caught.value, "reason", None) == "played_day_between"
