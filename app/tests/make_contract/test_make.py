"""Make: refusal order, what a success spends and takes, and the kept-input rule."""
from gotobeds_app.engine import EndSlot, Make, State, Wait, apply

from tests.make_contract import build as mb
from tests.visits_contract import build as vb

W = mb.world()


def day_one() -> State:
    return vb.start(W)


def test_make_spends_hours_takes_inputs_and_makes_one_remedy() -> None:
    before = day_one()
    after = apply(before, Make("r_tonic"), W)
    assert after.hours_left == before.hours_left - 2
    assert after.turn == before.turn + 1
    assert after.held("salt") == 1 and after.held("dew") == 4 and after.held("tonic") == 1
    assert after.held("tea") == 1 and after.held("fern") == 2 and after.held("draught") == 2
    assert (after.day, after.slot) == (before.day, before.slot)


def test_make_in_the_afternoon_works_too() -> None:
    state = vb.to_slot(day_one(), W, 1, "afternoon")
    assert apply(state, Make("r_tonic"), W).held("tonic") == 1


def test_making_twice_runs_out_of_the_input_held() -> None:
    state = apply(day_one(), Make("r_tonic"), W)  # salt 3 -> 1, recipe takes 2
    mb.refuses(state, Make("r_tonic"), W, "not_in_stock")


def test_input_held_exactly_the_count_the_recipe_takes_is_enough() -> None:
    w = mb.world({"salt": 2})
    state = apply(vb.start(w), Make("r_tonic"), w)
    assert state.held("salt") == 0 and ("salt", 0) not in state.stock


def test_not_in_stock_when_an_input_is_short() -> None:
    mb.refuses(day_one(), Make("r_salt9"), W, "not_in_stock")


def test_unknown_recipe() -> None:
    mb.refuses(day_one(), Make("nobody"), W, "unknown_recipe")
    mb.refuses(day_one(), Make("salt"), W, "unknown_recipe")  # an ingredient id is not a recipe id


def test_recipe_unknown_before_its_known_from_slot() -> None:
    day2 = vb.to_slot(day_one(), W, 2, "morning")
    mb.refuses(day2, Make("r_late"), W, "unknown_recipe")
    afternoon = vb.to_slot(day2, W, 2, "afternoon")
    assert apply(afternoon, Make("r_late"), W).held("balm") == 1


def test_recipe_stays_known_on_later_days() -> None:
    day5 = vb.to_slot(day_one(), W, 5, "afternoon")
    assert apply(day5, Make("r_late"), W).held("balm") == 1


def test_unknown_recipe_beats_wrong_slot() -> None:
    mb.refuses(vb.to_slot(day_one(), W, 1, "night"), Make("r_late"), W, "unknown_recipe")
    mb.refuses(vb.to_slot(day_one(), W, 1, "night"), Make("nobody"), W, "unknown_recipe")


def test_wrong_slot_is_the_night() -> None:
    night = vb.to_slot(day_one(), W, 1, "night")
    mb.refuses(night, Make("r_tonic"), W, "wrong_slot")
    mb.refuses(night, Make("r_bighours"), W, "wrong_slot")  # before hours and stock are looked at
    mb.refuses(night, Make("r_salt9"), W, "wrong_slot")


def test_closed_slot_is_refused_as_a_wait_would_be() -> None:
    closed = vb.to_slot(day_one(), W, 3, "morning")
    mb.refuses(closed, Wait(1), W, "slot_closed")
    mb.refuses(closed, Make("r_tonic"), W, "slot_closed")
    mb.refuses(vb.to_slot(day_one(), W, 4, "afternoon"), Make("r_tonic"), W, "slot_closed")


def test_hours_refused_before_stock() -> None:
    mb.refuses(day_one(), Make("r_bighours"), W, "not_enough_hours")  # also short of moss


def test_not_enough_hours_when_fewer_than_the_recipe_takes_remain() -> None:
    state = apply(day_one(), Wait(vb.hours("morning") - 1), W)
    assert state.hours_left == 1
    mb.refuses(state, Make("r_tonic"), W, "not_enough_hours")


def test_exactly_enough_hours_is_enough() -> None:
    state = apply(day_one(), Wait(vb.hours("morning") - 2), W)
    assert apply(state, Make("r_tonic"), W).hours_left == 0


def test_kept_input_is_returned_and_nothing_is_made() -> None:
    before = day_one()
    after = apply(before, Make("r_kept"), W)
    assert after.held("fern") == 2 and after.held("dew") == 4 and after.held("balm") == 0
    assert after.hours_left == before.hours_left - 1 and after.turn == before.turn + 1
    assert after.stock == tuple((k, v - 1 if k == "dew" else v) for k, v in before.stock)


def test_kept_input_must_still_be_held() -> None:
    w = mb.world({"fern": 0})
    mb.refuses(vb.start(w), Make("r_kept"), w, "not_in_stock")


def test_make_changes_nothing_but_stock_hours_and_turn() -> None:
    before = day_one()
    after = apply(before, Make("r_tonic"), W)
    for field in ("seed", "day", "slot", "beat", "ledger", "results", "draws"):
        assert getattr(after, field) == getattr(before, field)


def test_make_is_not_a_slot_change() -> None:
    state = apply(day_one(), EndSlot(), W)
    assert apply(state, Make("r_tonic"), W).slot == state.slot
