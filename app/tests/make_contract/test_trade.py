"""Trade against stock: what is paid, what is added, and the refusal order."""
from gotobeds_app.engine import TRADE_HOURS, State, Trade, Wait, World, apply

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def at_trade(w: World, beat: str = "t_a") -> State:
    return vb.to_counter(vb.start(w), w, beat)


def test_trade_pays_the_first_wanted_remedy_held_and_adds_every_offer() -> None:
    w = mb.world({"tonic": 2})  # wants [tonic, tea]: both held, tonic is first
    before = at_trade(w)
    after = apply(before, Trade("t_a"), w)
    assert after.held("tonic") == 1 and after.held("tea") == 1
    assert after.held("salt") == before.held("salt") + 1 and after.held("moss") == before.held("moss") + 1
    assert after.hours_left == before.hours_left - TRADE_HOURS and after.turn == before.turn + 1
    assert after.results[-1] == ("t_a", "traded")


def test_trade_falls_through_to_the_next_wanted_remedy() -> None:
    w = mb.world()  # tonic 0, tea 1
    after = apply(at_trade(w), Trade("t_a"), w)
    assert after.held("tea") == 0 and after.held("tonic") == 0
    assert after.held("salt") == 4 and after.held("moss") == 1


def test_trade_pays_only_one_remedy() -> None:
    w = mb.world({"tonic": 5, "tea": 5})
    before = at_trade(w)
    after = apply(before, Trade("t_a"), w)
    assert (after.held("tonic"), after.held("tea")) == (4, 5)


def test_offered_ingredient_new_to_stock_appears_sorted() -> None:
    w = mb.world()
    after = apply(at_trade(w), Trade("t_a"), w)
    assert ("moss", 1) in after.stock and list(after.stock) == sorted(after.stock)


def test_not_in_stock_when_no_wanted_remedy_is_held() -> None:
    w = mb.world()
    mb.refuses(at_trade(w, "t_b"), Trade("t_b"), w, "not_in_stock")  # wants only tonic


def test_not_here() -> None:
    w = mb.world({"tonic": 2})
    mb.refuses(at_trade(w, "t_a"), Trade("t_b"), w, "not_here")
    mb.refuses(at_trade(w, "t_a"), Trade("nobody"), w, "not_here")


def test_not_here_beats_stock() -> None:
    w = mb.world()
    mb.refuses(at_trade(w, "t_a"), Trade("t_b"), w, "not_here")  # t_b would also lack stock


def test_slot_closed_beats_stock() -> None:
    w = mb.world({"tea": 0})  # nothing to pay with, and the slot is closed
    state = vb.to_counter(vb.to_slot(vb.start(w), w, 3, "morning"), w, "t_a")
    mb.refuses(state, Trade("t_a"), w, "slot_closed")


def test_not_enough_hours_beats_stock() -> None:
    w = mb.world({"tea": 0})
    state = apply(at_trade(w), Wait(vb.hours("morning") - TRADE_HOURS + 1), w)
    mb.refuses(state, Trade("t_a"), w, "not_enough_hours")


def test_trade_succeeds_with_exactly_the_hours() -> None:
    w = mb.world()
    state = apply(at_trade(w), Wait(vb.hours("morning") - TRADE_HOURS), w)
    assert apply(state, Trade("t_a"), w).hours_left == 0
