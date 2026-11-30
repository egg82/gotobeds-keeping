"""Deadlines: a commission is servable through the end of its due day; entering a later day takes it off the ledger
recording "none", in ledger order."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Open, Serve, State, Wait, WaitFor, World, apply, preview_wait

from tests.visits_contract import build as b


def opened(w: World, n: int) -> State:
    state = b.start(w)
    for _ in range(n):
        state = apply(state, Next(), w)
    return state


def test_a_commission_is_still_open_on_its_due_day() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = b.to_slot(opened(w, 1), w, 2, "morning")
    assert state.ledger == (Open("d_one", 2),) and state.results == ()
    state = b.to_slot(state, w, 2, "night")
    assert state.ledger == (Open("d_one", 2),) and state.results == ()


def test_entering_the_day_after_the_due_day_by_end_slot_records_none() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    night = b.to_slot(opened(w, 1), w, 2, "night")
    after = apply(night, EndSlot(), w)
    assert after.day == 3
    assert (after.ledger, after.results) == ((), (("d_one", "none"),))


def test_the_boundary_holds_for_a_longer_due() -> None:
    w = b.world([(1, b.day_of(["d_three"]))])
    state = b.to_slot(opened(w, 1), w, 4, "night")
    assert state.ledger == (Open("d_three", 4),)
    assert apply(state, EndSlot(), w).results == (("d_three", "none"),)


def test_nothing_leaves_on_a_slot_change_inside_a_day() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = opened(w, 1)
    for _ in range(5):
        state = apply(state, EndSlot(), w)
        assert state.day <= 2 and state.ledger == (Open("d_one", 2),)


def test_a_wait_changes_no_deadline() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = apply(opened(w, 1), Wait(2), w)
    assert state.ledger == (Open("d_one", 2),) and state.results == ()


def test_a_wait_for_to_the_due_day_keeps_the_commission() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    after = apply(opened(w, 1), WaitFor("tue"), w)
    assert (after.day, after.ledger, after.results) == (2, (Open("d_one", 2),), ())


def test_a_wait_for_past_the_due_day_records_none() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    after = apply(opened(w, 1), WaitFor("wed"), w)
    assert (after.day, after.ledger, after.results) == (3, (), (("d_one", "none"),))


def test_a_commission_opened_by_the_wait_for_itself_can_expire_in_it() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    after = apply(b.start(w), WaitFor("wed"), w)
    assert (after.ledger, after.results) == ((), (("d_one", "none"),))


def test_those_due_leave_in_ledger_order_not_due_order() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    after = apply(opened(w, 3), WaitFor("fri"), w)
    assert after.day == 5 and after.ledger == ()
    assert after.results == (("d_three", "none"), ("d_one", "none"), ("d_two", "none"))


def test_only_those_due_before_the_arrival_leave() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    after = apply(opened(w, 3), WaitFor("thu"), w)
    assert after.day == 4
    assert after.ledger == (Open("d_three", 4),)
    assert after.results == (("d_one", "none"), ("d_two", "none"))


def test_the_beats_of_the_last_night_go_before_the_deadlines_are_recorded() -> None:
    w = b.world([(1, b.day_of(["d_one"])), (2, b.day_of([], [], ["t_two"]))])
    night = b.to_slot(opened(w, 1), w, 2, "night")
    after = apply(night, EndSlot(), w)
    assert after.results == (("t_two", "left"), ("d_one", "none"))


def test_a_served_commission_never_expires() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    served = apply(opened(w, 1), Serve("d_one", "c1", "r1"), w)
    later = b.to_slot(served, w, 5, "morning")
    assert later.results == (("d_one", "cured_a"),)


@pytest.mark.parametrize("target,day,left", [("tue", 2, []), ("wed", 3, ["d_one"]), ("thu", 4, ["d_one", "d_two"])])
def test_wait_for_and_end_slot_agree_on_what_leaves(target: str, day: int, left: list[str]) -> None:
    w = b.world([(1, b.day_of(["d_one", "d_two", "d_three"]))])
    by_wait = apply(opened(w, 3), WaitFor(target), w)
    by_slots = b.to_slot(opened(w, 3), w, day, "morning")
    assert [v for v, r in by_wait.results if r == "none"] == left
    assert by_wait.ledger == by_slots.ledger and by_wait.results == by_slots.results


# preview_wait's due list.

def due(state: State, w: World, target: str) -> list[tuple[int, str, str]]:
    return [(d.day, d.kind, d.ref) for d in preview_wait(state, w, target).due]


def test_the_due_list_names_each_commission_falling_on_a_day_that_passes() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    state = opened(w, 3)
    assert due(state, w, "fri") == [(2, "commission", "d_one"), (3, "commission", "d_two"), (4, "commission", "d_three")]


def test_the_due_list_is_in_day_order_then_ledger_order() -> None:
    w = b.world([(1, b.day_of(["d_alt", "d_one", "d_three"]))])
    assert due(opened(w, 3), w, "fri") == [(2, "commission", "d_one"), (4, "commission", "d_alt"),
                                           (4, "commission", "d_three")]
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_alt"]))])
    assert due(opened(w, 3), w, "fri") == [(2, "commission", "d_one"), (4, "commission", "d_three"),
                                           (4, "commission", "d_alt")]


def test_a_commission_due_on_the_arrival_day_or_later_is_not_listed() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    state = opened(w, 3)
    assert due(state, w, "thu") == [(2, "commission", "d_one"), (3, "commission", "d_two")]
    assert due(state, w, "tue") == []


def test_a_commission_due_today_is_listed() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = b.to_slot(opened(w, 1), w, 2, "afternoon")
    assert due(state, w, "wed") == [(2, "commission", "d_one")]


def test_an_empty_ledger_has_an_empty_due_list() -> None:
    w = b.standard()
    assert due(b.start(w), w, "tue") == []


def test_the_due_list_is_what_apply_then_takes_off_the_ledger() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    state = opened(w, 3)
    for target in ("tue", "wed", "thu", "fri"):
        listed = {ref for _, _, ref in due(state, w, target)}
        gone = {v for v, r in apply(state, WaitFor(target), w).results if r == "none"}
        assert listed == gone


def test_a_preview_changes_nothing() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = opened(w, 1)
    snapshot = repr(state)
    due(state, w, "fri")
    assert repr(state) == snapshot
