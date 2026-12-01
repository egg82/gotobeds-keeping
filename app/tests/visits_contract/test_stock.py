"""Stock through trades and serves: a trade pays one wanted remedy and takes in what is offered; a serve whose outcome
names `hands_over` takes that remedy; refused `not_in_stock` without it, after every other refusal."""
from gotobeds_app.engine import EndSlot, Make, Next, Serve, Trade, Wait, apply, counter, new_game, replay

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


def test_a_serve_that_hands_over_a_remedy_takes_one_from_stock() -> None:
    w = s.world()
    after = apply(new_game(1, w), Serve("d_three", "c1", "r1"), w)
    assert after.results == (("d_three", "cured_a"),)
    assert after.held("tea") == 8


def test_a_serve_whose_outcome_hands_over_nothing_leaves_stock_alone() -> None:
    w = s.world(tea=0)
    before = new_game(1, w)
    after = apply(before, Serve("d_three", "c1", "r2"), w)
    assert after.results == (("d_three", "worse_a"),) and after.stock == before.stock


def test_a_serve_without_the_remedy_is_not_in_stock_and_changes_nothing() -> None:
    w = s.world(tea=0)
    state = new_game(1, w)
    snapshot = repr(state)
    assert b.refusal(state, Serve("d_three", "c1", "r1"), w) == "not_in_stock"
    assert repr(state) == snapshot and counter(state, w) == "d_three"


def test_fizzled_and_not_here_come_before_not_in_stock() -> None:
    w = s.world(tea=0)
    state = new_game(1, w)
    assert b.refusal(state, Serve("d_three", "c2", "r1"), w) == "fizzled"
    assert b.refusal(state, Serve("d_one", "c1", "r1"), w) == "not_here"


def test_a_commission_left_for_want_of_a_remedy_is_served_from_the_ledger_once_it_is_made() -> None:
    w = s.world(((1, b.day_of(["d_three"])),), tea=0)
    state = apply(new_game(1, w), Next(), w)
    assert [o.visit for o in state.ledger] == ["d_three"]
    state = apply(apply(state, EndSlot(), w), Make("brew"), w)
    served = apply(state, Serve("d_three", "c1", "r1"), w)
    assert (served.ledger, served.held("tea"), served.results) == ((), 0, (("d_three", "cured_a"),))


def test_a_log_through_trades_serves_and_makes_replays_exactly() -> None:
    w = s.world(((1, b.day_of(["d_three", "t_one"])),), tea=0)
    log = [Next(), EndSlot(), Make("brew"), Serve("d_three", "c1", "r1")]
    state = new_game(3, w)
    for command in log:
        state = apply(state, command, w)
    assert replay(3, log, w) == state
    assert state.stock == (("eel", 1), ("salt", 1))
