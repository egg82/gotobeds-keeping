"""HandOver: free, any slot, and the refusal order."""
from gotobeds_app.engine import EndSlot, HandOver, Serve, State, Wait, World, apply

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def owed(w: World) -> State:
    state = vb.to_counter(vb.start(w), w, "d_owe")
    return vb.owing(state, w, Serve("d_owe", "c1", "r1"), "draught")


def test_hand_over_takes_the_remedy_concludes_and_costs_no_hours() -> None:
    w = mb.world()
    before = owed(w)
    after = apply(before, HandOver("d_owe"), w)
    assert after.held("draught") == before.held("draught") - 1 == 1
    assert mb.ids(after) == [] and after.results == before.results + (("d_owe", "cured_a"),)
    assert after.hours_left == before.hours_left and after.turn == before.turn + 1
    assert (after.day, after.slot) == (before.day, before.slot)


def test_hand_over_works_with_no_hours_left() -> None:
    w = mb.world()
    state = owed(w)
    state = apply(state, Wait(state.hours_left), w)
    assert state.hours_left == 0
    assert mb.ids(apply(state, HandOver("d_owe"), w)) == []


def test_hand_over_works_in_every_slot_including_a_closed_one() -> None:
    w = mb.world()
    state = owed(w)
    for slot, day in (("afternoon", 1), ("night", 1), ("morning", 3)):  # day 3 morning is closed
        later = vb.to_slot(state, w, day, slot)
        assert apply(later, HandOver("d_owe"), w).results[-1] == ("d_owe", "cured_a")


def test_hand_over_the_last_one_drops_the_id_from_stock() -> None:
    w = mb.world({"draught": 1})
    after = apply(owed(w), HandOver("d_owe"), w)
    assert after.held("draught") == 0 and all(k != "draught" for k, _ in after.stock)


def test_hand_over_takes_the_commissions_own_remedy() -> None:
    w = mb.world()
    state = vb.to_counter(vb.start(w), w, "d_owe_b")
    state = apply(state, Serve("d_owe_b", "c1", "r1"), w)  # owes tonic
    mb.refuses(state, HandOver("d_owe_b"), w, "not_in_stock")  # draught is held, tonic is not


def test_not_owed_when_unknown_or_not_on_the_ledger() -> None:
    w = mb.world()
    state = owed(w)
    mb.refuses(state, HandOver("nobody"), w, "not_owed")
    mb.refuses(state, HandOver("d_plain"), w, "not_owed")
    mb.refuses(vb.start(w), HandOver("d_owe"), w, "not_owed")


def test_not_owed_when_on_the_ledger_undiagnosed() -> None:
    w = mb.world()
    state = apply(vb.to_slot(vb.start(w), w, 1, "afternoon"), EndSlot(), w)
    assert "d_undiag" in mb.ids(state)
    mb.refuses(state, HandOver("d_undiag"), w, "not_owed")


def test_not_owed_after_it_was_handed_over() -> None:
    w = mb.world()
    state = apply(owed(w), HandOver("d_owe"), w)
    mb.refuses(state, HandOver("d_owe"), w, "not_owed")


def test_not_owed_after_it_lapsed() -> None:
    w = mb.world()
    state = vb.to_slot(owed(w), w, 5, "morning")
    mb.refuses(state, HandOver("d_owe"), w, "not_owed")


def test_not_in_stock_when_the_remedy_is_gone() -> None:
    w = mb.world({"draught": 0})
    mb.refuses(owed(w), HandOver("d_owe"), w, "not_in_stock")


def test_not_owed_beats_not_in_stock() -> None:
    w = mb.world({"draught": 0})
    mb.refuses(owed(w), HandOver("nobody"), w, "not_owed")
