"""Make: refusal order, what a success spends and takes, and the kept-input rule."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Make, State, Wait, Recipe, apply, forget, hours_now, makeable, memory_at_stake

from gotobeds_app.api.stock_views import recipes_view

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


def test_hours_fall_with_times_made_and_the_last_entry_holds() -> None:
    state = replace(day_one(), hours_left=20)
    spent: list[int] = []
    for _ in range(4):
        after = apply(state, Make("r_mastery"), W)
        spent.append(state.hours_left - after.hours_left)
        state = after
    assert spent == [3, 2, 1, 1]
    assert dict(state.made) == {"r_mastery": 4}


def test_the_hours_shown_are_those_the_make_is_refused_on() -> None:
    state = day_one()
    state = apply(state, Wait(state.hours_left - 2), W)
    mb.refuses(state, Make("r_mastery"), W, "not_enough_hours")
    assert all(r.id != "r_mastery" for r in makeable(state, W))


def test_a_make_that_stops_on_a_kept_input_does_not_count() -> None:
    after = apply(day_one(), Make("r_kept"), W)
    assert after.made == ()


def test_each_recipe_counts_by_itself() -> None:
    state = apply(apply(replace(day_one(), hours_left=20), Make("r_mastery"), W), Make("r_tonic"), W)
    assert state.made == (("r_mastery", 1), ("r_tonic", 1))
    assert hours_now(state, W.content.recipes[0]) == 2


def test_the_listing_the_page_draws_states_the_hours_the_next_make_costs() -> None:
    def shown(state: State) -> int:
        return next(r.hours for r in recipes_view(state, W) if r.id == "r_mastery")

    state = replace(day_one(), hours_left=20)
    first = shown(state)
    after = apply(state, Make("r_mastery"), W)
    assert (first, shown(after)) == (3, 2)
    assert shown(after) == after.hours_left - apply(after, Make("r_mastery"), W).hours_left



def test_forgetting_blanks_the_most_made_recipe_and_making_it_again_relearns_it_at_first_make_hours() -> None:
    once = apply(day_one(), Make("r_mastery"), W)
    twice = apply(apply(once, EndSlot(), W), Make("r_mastery"), W)
    state = twice
    assert (hours_now(state, recipe("r_mastery")), memory_at_stake(state)) == (1, "r_mastery")
    gone = replace(forget(state), hours_left=4)
    assert gone.forgotten == ("r_mastery",) and hours_now(gone, recipe("r_mastery")) == 3 and gone.made == ()
    assert "r_mastery" in [r.id for r in makeable(gone, W)]
    back = apply(gone, Make("r_mastery"), W)
    assert back.forgotten == () and dict(back.made) == {"r_mastery": 1}
    assert forget(day_one()) == day_one()


def test_a_tie_in_times_made_goes_to_the_most_recently_made() -> None:
    state = replace(day_one(), made=(("r_mastery", 1), ("r_tonic", 1)), last_made=("r_tonic", "r_mastery"))
    assert memory_at_stake(state) == "r_mastery"
    assert memory_at_stake(replace(state, last_made=("r_mastery", "r_tonic"))) == "r_tonic"


def recipe(ident: str) -> Recipe:
    return next(r for r in W.content.recipes if r.id == ident)
