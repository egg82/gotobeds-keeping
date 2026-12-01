"""Stock through trades: a trade pays one wanted remedy and takes in what is offered; refused `not_in_stock` without
one, after every other refusal. Serving and handing over: `test_hand_over.py`."""
from gotobeds_app.engine import EndSlot, Make, Trade, Wait, apply, counter, new_game

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s


def test_a_trade_pays_one_wanted_remedy_and_takes_in_each_offered_ingredient() -> None:
    w = s.world()
    before = b.to_counter(new_game(1, w), w, "t_one")
    after = apply(before, Trade("t_one"), w)
    assert (before.held("tea"), after.held("tea")) == (9, 8)
    assert (before.held("salt"), after.held("salt")) == (3, 4)
    assert after.results[-1] == ("t_one", "traded")


def test_a_trade_with_no_wanted_remedy_in_stock_is_not_in_stock_and_the_visitor_stays() -> None:
    w = s.world(tea=0)
    state = b.to_counter(new_game(1, w), w, "t_one")
    snapshot = repr(state)
    assert b.refusal(state, Trade("t_one"), w) == "not_in_stock"
    assert repr(state) == snapshot and counter(state, w) == "t_one"


def test_a_made_remedy_pays_for_a_trade() -> None:
    w = s.world(((1, b.day_of([], [], [])), (2, b.day_of(["t_one"]))), tea=0)
    state = apply(apply(new_game(1, w), EndSlot(), w), Make("brew"), w)
    state = apply(apply(state, EndSlot(), w), EndSlot(), w)
    assert (state.day, counter(state, w), state.held("tea")) == (2, "t_one", 1)
    assert apply(state, Trade("t_one"), w).held("tea") == 0


def test_not_enough_hours_comes_before_not_in_stock_for_a_trade() -> None:
    w = s.world(((1, b.day_of(["t_one"])),), tea=0)
    state = apply(new_game(1, w), Wait(b.hours("morning")), w)
    assert b.refusal(state, Trade("t_one"), w) == "not_enough_hours"
