"""Trade: takes the trade the trade visit at the counter offers, for TRADE_HOURS of the slot. Its
price and its refusals: `make_contract/test_trade.py`."""

from gotobeds_app.engine import TRADE_HOURS, State, Trade, Wait, World, apply, counter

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


def test_spending_the_slots_last_hour_on_a_trade_does_not_end_it() -> None:
    w = b.world([(1, b.day_of(["t_one", "s_one"]))])
    state = apply(b.start(w), Wait(b.hours("morning") - TRADE_HOURS), w)
    after = apply(state, Trade("t_one"), w)
    assert (after.hours_left, after.slot, after.day) == (0, state.slot, 1)
    assert counter(after, w) == "s_one"


def test_a_trade_taken_cannot_be_taken_again() -> None:
    w = b.standard()
    after = apply(at_trade(w), Trade("t_one"), w)
    assert b.refusal(after, Trade("t_one"), w) == "not_here"
