"""The chapter skip is part of ending a night: from an arc's end with the ledger empty as the next day begins, `EndSlot`
lands on the next played day's morning, and `preview_end_slot` says so first; otherwise the night ends as any night."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Next, Open, Slot, State, World, apply, preview_end_slot, replay

from tests.skip_contract.worlds import LINE, arc_world, quiet
from tests.visits_contract import build as b


def night(w: World, day: int = 1) -> State:
    return b.to_slot(b.start(w), w, day, "night")


def test_ending_an_arc_night_with_nothing_open_lands_on_the_next_played_day() -> None:
    w = quiet()
    before = night(w)
    preview = preview_end_slot(before, w)
    assert [d.day for d in preview.skipped] == [2, 3, 4] and preview.skip_line == LINE
    assert preview.skipped == tuple(w.calendar.facts(d) for d in (2, 3, 4))
    assert (preview.arrives, preview.next_slot, preview.lapses) == (w.calendar.facts(5), Slot.MORNING, ())
    after = apply(before, EndSlot(), w)
    assert (after.day, after.slot, after.hours_left, after.beat, after.turn) == (5, Slot.MORNING, 4, 0, before.turn + 1)
    assert (after.ledger, after.results, after.stock) == (before.ledger, before.results, before.stock)


def test_anything_open_as_the_next_day_begins_means_no_skip() -> None:
    w = quiet()
    for entry in (Open("d_three", 2), Open("d_three", 9, "tea", "cured_a")):
        before = replace(night(w), ledger=(entry,))
        preview = preview_end_slot(before, w)
        assert (preview.skipped, preview.skip_line, preview.arrives.day) == ((), None, 2)
        assert apply(before, EndSlot(), w).day == 2


def test_a_commission_lapsing_at_dawn_is_closed_so_the_skip_runs_and_says_what_lapsed() -> None:
    w = quiet()
    before = replace(night(w), ledger=(Open("d_three", 1),))
    preview = preview_end_slot(before, w)
    assert [d.ref for d in preview.lapses] == ["d_three"] and preview.arrives.day == 5
    after = apply(before, EndSlot(), w)
    assert (after.day, after.ledger, after.results[-1]) == (5, (), ("d_three", "none"))


def test_a_commission_tonight_opens_keeps_the_days_played_and_one_that_leaves_does_not() -> None:
    opens = arc_world(((1, b.day_of([], [], ["d_two"])), (5, b.day_of())), 1)
    assert preview_end_slot(night(opens), opens).arrives.day == 2
    leaves = arc_world(((1, b.day_of([], [], ["d_free"])), (5, b.day_of())), 1)
    assert [d.day for d in preview_end_slot(night(leaves), leaves).skipped] == [2, 3, 4]
    assert apply(night(leaves), EndSlot(), leaves).results == (("d_free", "left"),)


def test_the_skip_waits_for_the_ledger_to_empty_and_runs_from_that_night() -> None:
    w = arc_world(((1, b.day_of(["d_three"])), (9, b.day_of())), 1)
    state = night(w)
    assert state.ledger == (Open("d_three", 4),)
    for day in (1, 2, 3):
        assert preview_end_slot(night(w, day), w).arrives.day == day + 1
    assert [d.day for d in preview_end_slot(night(w, 4), w).skipped] == [5, 6, 7, 8]
    assert apply(night(w, 4), EndSlot(), w).day == 9


def test_no_later_played_day_means_no_skip_and_the_calendar_runs_on() -> None:
    w = arc_world(((1, b.day_of(["s_one"])),), 1)
    preview = preview_end_slot(night(w), w)
    assert (preview.skipped, preview.skip_line, preview.arrives.day) == ((), None, 2)
    assert apply(night(w, 3), EndSlot(), w).day == 4


def test_no_skip_when_the_next_played_day_is_tomorrow_or_no_arc_has_ended() -> None:
    tomorrow = arc_world(((1, b.day_of(["s_one"])), (2, b.day_of(["s_two"]))), 1)
    shown = preview_end_slot(night(tomorrow), tomorrow)
    assert (shown.skipped, shown.skip_line, shown.arrives.day) == ((), None, 2)
    no_arc = arc_world(((1, b.day_of(["s_one"])), (5, b.day_of(["s_two"]))), 99)
    assert preview_end_slot(night(no_arc), no_arc).skipped == ()
    past = arc_world(((1, b.day_of(["s_one"])), (5, b.day_of(["s_two"])), (9, b.day_of())), 1)
    assert preview_end_slot(night(past, 5), past).arrives.day == 6


def test_only_the_night_skips() -> None:
    w = quiet()
    for slot in ("morning", "afternoon"):
        state = b.to_slot(b.start(w), w, 1, slot)
        preview = preview_end_slot(state, w)
        assert (preview.skipped, preview.skip_line, preview.arrives.day) == ((), None, 1)


def test_a_log_through_a_skip_replays_exactly() -> None:
    w = arc_world(((1, b.day_of(["d_three"])), (9, b.day_of(["s_two"]))), 1)
    log = [Next(), *[EndSlot()] * 12, Next(), EndSlot()]
    live = b.start(w, 7)
    for command in log:
        live = apply(live, command, w)
    assert live.day == 9 and replay(7, log, w) == live
