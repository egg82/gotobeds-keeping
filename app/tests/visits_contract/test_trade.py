"""Trade: takes the trade the trade visit at the counter offers, for TRADE_HOURS of the slot, refused as a Wait of that
many hours would be, and not_here first."""
import pytest

from gotobeds_app.engine import TRADE_HOURS, Next, State, Trade, Wait, WaitFor, World, apply, counter

from tests.visits_contract import build as b


def at_trade(w: World) -> State:
    return b.to_counter(b.start(w), w, "t_one")


def test_a_trade_costs_trade_hours_records_traded_and_puts_the_beat_behind() -> None:
    w = b.standard()
    before = at_trade(w)
    after = apply(before, Trade("t_one"), w)
    assert after.hours_left == before.hours_left - TRADE_HOURS
    assert after.results == before.results + (("t_one", "traded"),)
    assert (after.beat, counter(after, w)) == (before.beat + 1, "d_free")
    assert (after.slot, after.day, after.ledger) == (before.slot, before.day, before.ledger)
    assert after.turn == before.turn + 1


def test_trade_hours_is_a_positive_whole_number_of_hours() -> None:
    assert isinstance(TRADE_HOURS, int) and TRADE_HOURS >= 1


def test_spending_the_slots_last_hour_on_a_trade_does_not_end_it() -> None:
    w = b.world([(1, b.day_of(["t_one", "s_one"]))])
    state = apply(b.start(w), Wait(b.hours("morning") - TRADE_HOURS), w)
    after = apply(state, Trade("t_one"), w)
    assert (after.hours_left, after.slot, after.day) == (0, state.slot, 1)
    assert counter(after, w) == "s_one"


def test_a_trade_with_too_few_hours_left_is_not_enough_hours_and_changes_nothing() -> None:
    w = b.world([(1, b.day_of(["t_one"]))])
    state = apply(b.start(w), Wait(b.hours("morning") - TRADE_HOURS + 1), w)
    assert state.hours_left == TRADE_HOURS - 1
    snapshot = repr(state)
    assert b.refusal(state, Trade("t_one"), w) == "not_enough_hours"
    assert repr(state) == snapshot


def test_a_trade_in_a_closed_slot_is_slot_closed() -> None:
    w = b.standard()
    closed = apply(b.start(w), WaitFor("wed"), w)
    assert counter(closed, w) == "t_two"
    assert b.refusal(closed, Trade("t_two"), w) == "slot_closed"


def test_the_beat_stays_at_the_counter_after_a_refused_trade() -> None:
    w = b.standard()
    closed = apply(b.start(w), WaitFor("wed"), w)
    results = closed.results
    assert b.refusal(closed, Trade("t_two"), w) == "slot_closed"
    assert closed.results == results
    assert (closed.beat, counter(closed, w)) == (0, "t_two")


def test_not_here_comes_before_slot_closed() -> None:
    w = b.standard()
    closed = apply(b.start(w), WaitFor("wed"), w)
    assert b.refusal(closed, Trade("t_one"), w) == "not_here"
    assert b.refusal(closed, Trade("nobody"), w) == "not_here"


def test_not_here_comes_before_not_enough_hours() -> None:
    w = b.standard()
    empty = apply(b.start(w), Wait(b.hours("morning")), w)
    assert empty.hours_left == 0
    assert b.refusal(empty, Trade("t_one"), w) == "not_here"


@pytest.mark.parametrize("visit", ["d_three", "s_one", "nobody", ""])
def test_a_trade_for_anything_but_the_trade_visit_at_the_counter_is_not_here(visit: str) -> None:
    w = b.world([(1, b.day_of(["d_three", "s_one", "t_one"]))])
    state = b.start(w)
    assert b.refusal(state, Trade(visit), w) == "not_here"
    assert b.refusal(b.to_counter(state, w, "s_one"), Trade(visit), w) == "not_here"


def test_the_diagnosis_or_scene_at_the_counter_is_not_a_trade() -> None:
    w = b.standard()
    state = b.start(w)
    assert counter(state, w) == "d_three"
    assert b.refusal(state, Trade("d_three"), w) == "not_here"
    scene = apply(state, Next(), w)
    assert counter(scene, w) == "s_one"
    assert b.refusal(scene, Trade("s_one"), w) == "not_here"


def test_a_trade_visit_later_in_the_slot_is_not_here_yet() -> None:
    w = b.standard()
    assert b.refusal(b.start(w), Trade("t_one"), w) == "not_here"


def test_a_trade_visit_in_another_slot_is_not_here() -> None:
    w = b.world([(1, b.day_of(["s_one"], ["t_one"]))])
    assert b.refusal(b.start(w), Trade("t_one"), w) == "not_here"


def test_a_trade_taken_cannot_be_taken_again() -> None:
    w = b.standard()
    after = apply(at_trade(w), Trade("t_one"), w)
    assert b.refusal(after, Trade("t_one"), w) == "not_here"


def test_a_trade_left_by_next_cannot_be_taken() -> None:
    w = b.standard()
    left = apply(at_trade(w), Next(), w)
    assert b.refusal(left, Trade("t_one"), w) == "not_here"


def test_two_trades_in_a_slot_cost_two_lots_of_hours_in_order() -> None:
    w = b.world([(1, b.day_of(["t_one", "t_two"]))])
    state = apply(apply(b.start(w), Trade("t_one"), w), Trade("t_two"), w)
    assert state.hours_left == b.hours("morning") - 2 * TRADE_HOURS
    assert state.results == (("t_one", "traded"), ("t_two", "traded"))
