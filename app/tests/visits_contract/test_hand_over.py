"""Serve and HandOver: a diagnosis whose outcome names `hands_over` leaves the visit owed on the ledger, and HandOver
later gives the remedy from stock and concludes it. Fixtures: `stocked.py`."""
import pytest

from gotobeds_app.engine import (EndSlot, HandOver, Make, Next, Open, Serve, Wait, WaitFor, apply, counter, from_wire,
                                 new_game, owed, replay, to_wire)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED = Serve("d_three", "c1", "r1")  # cured_a: owes tea
WORSE = Serve("d_three", "c1", "r2")  # worse_a: owes brine
SLEPT = Serve("d_three", "c2", "r2")  # slept_a: owes nothing


def test_a_serve_that_owes_leaves_the_visit_owed_and_moves_the_counter_on() -> None:
    w = s.world()
    before = new_game(1, w)
    after = b.owing(before, w, CURED, "tea")
    assert after.ledger == (Open("d_three", 1 + b.DUE_IN["d_three"], "tea", "cured_a"),)
    assert after.results == () and after.stock == before.stock
    assert (after.beat, counter(after, w), after.hours_left) == (1, "s_one", before.hours_left)


def test_a_serve_at_the_counter_with_the_remedy_on_the_shelf_hands_it_over_at_once() -> None:
    w = s.world()
    before = new_game(1, w)
    after = apply(before, CURED, w)
    assert after.ledger == () and after.results == (("d_three", "cured_a"),)
    assert after.held("tea") == before.held("tea") - 1 and counter(after, w) == "s_one"


def test_a_wrong_diagnosis_owes_the_remedy_its_outcome_names() -> None:
    w = s.world()
    assert apply(new_game(1, w), WORSE, w).ledger == (Open("d_three", 4, "brine", "worse_a"),)


def test_a_serve_whose_outcome_owes_nothing_concludes_as_before() -> None:
    w = s.world(tea=0)
    after = apply(new_game(1, w), SLEPT, w)
    assert (after.results, after.ledger) == ((("d_three", "slept_a"),), ())


def test_serving_a_commission_from_the_wall_keeps_its_due_day_and_its_place() -> None:
    w = s.world(((1, b.day_of(["d_one", "d_three"])),))
    state = apply(apply(new_game(1, w), Next(), w), Next(), w)
    assert [(o.visit, o.due) for o in state.ledger] == [("d_one", 2), ("d_three", 4)]
    state = apply(apply(state, EndSlot(), w), CURED, w)  # tea on the shelf, but he is not at the counter
    assert state.ledger == (Open("d_one", 2), Open("d_three", 4, "tea", "cured_a"))


def test_an_owed_visit_cannot_be_served_again() -> None:
    w = s.world()
    state = b.owing(new_game(1, w), w, CURED, "tea")
    assert b.refusal(state, CURED, w) == "already_owed"
    assert b.refusal(state, SLEPT, w) == "already_owed"


def test_hand_over_takes_the_remedy_concludes_the_visit_and_is_free() -> None:
    w = s.world()
    state = apply(b.owing(new_game(1, w), w, CURED, "tea"), Next(), w)
    assert counter(state, w) == "t_one"
    handed = apply(state, HandOver("d_three"), w)
    assert (handed.held("tea"), handed.ledger, handed.results[-1]) == (8, (), ("d_three", "cured_a"))
    assert (handed.hours_left, handed.beat, handed.turn) == (state.hours_left, state.beat, state.turn + 1)


def test_handing_over_to_a_villager_whose_scene_is_at_the_counter_ends_the_scene() -> None:
    w = s.world()
    state = apply(b.owing(new_game(1, w), w, CURED, "tea"), Wait(b.hours("morning")), w)
    assert counter(state, w) == "s_one" and "wilf" in next(x for x in w.content.scenes if x.id == "s_one").cast
    handed = apply(state, HandOver("d_three"), w)
    assert handed.results == (("d_three", "cured_a"), ("s_one", "seen"))
    assert (handed.hours_left, handed.beat) == (0, state.beat + 1)
    assert owed(state, "d_three") is not None and owed(handed, "d_three") is None


def test_hand_over_works_in_a_closed_slot() -> None:
    w = s.world(((1, b.day_of(["d_three"])),))
    state = apply(b.owing(new_game(1, w), w, CURED, "tea"), WaitFor("wed"), w)
    assert (state.day, state.hours_left) == (3, 0)
    assert apply(state, HandOver("d_three"), w).results == (("d_three", "cured_a"), ("r_d_three", "seen"))


@pytest.mark.parametrize("visit", ["d_three", "d_one", "s_one", "nobody", ""])
def test_hand_over_of_anything_not_owed_is_not_owed(visit: str) -> None:
    w = s.world()
    assert b.refusal(new_game(1, w), HandOver(visit), w) == "not_owed"


def test_an_undiagnosed_commission_is_not_owed() -> None:
    w = s.world()
    state = apply(new_game(1, w), Next(), w)
    assert state.ledger == (Open("d_three", 4),)
    assert b.refusal(state, HandOver("d_three"), w) == "not_owed"


def test_hand_over_without_the_remedy_is_not_in_stock_and_changes_nothing() -> None:
    w = s.world(tea=0)
    state = b.owing(new_game(1, w), w, CURED, "tea")
    snapshot = repr(state)
    assert b.refusal(state, HandOver("d_three"), w) == "not_in_stock"
    assert repr(state) == snapshot


def test_a_handed_over_visit_is_not_owed_any_more() -> None:
    w = s.world()
    state = apply(b.owing(new_game(1, w), w, CURED, "tea"), HandOver("d_three"), w)
    assert b.refusal(state, HandOver("d_three"), w) == "not_owed"


def test_an_owed_visit_never_handed_over_lapses_as_none() -> None:
    w = s.world(((1, b.day_of(["d_one"])),))
    state = b.owing(new_game(1, w), w, Serve("d_one", "c1", "r1"), "tea")
    assert state.ledger == (Open("d_one", 2, "tea", "cured_a"),)
    state = b.passes(state, w, 6)
    assert (state.day, state.ledger, state.results) == (3, (), (("d_one", "none"),))


def test_the_remedy_made_after_the_diagnosis_is_handed_over() -> None:
    w = s.world(((1, b.day_of(["d_three"])),), tea=0)
    state = apply(apply(b.owing(new_game(1, w), w, CURED, "tea"), EndSlot(), w), Make("brew"), w)
    handed = apply(state, HandOver("d_three"), w)
    assert (handed.held("tea"), handed.results) == (0, (("d_three", "cured_a"), ("r_d_three", "seen")))


def test_a_hand_over_at_an_empty_counter_plays_the_return_scene_nothing_was_set_aside_for() -> None:
    w = s.world(((1, b.day_of(["d_three"])),), tea=0)
    state = apply(apply(b.owing(new_game(1, w), w, CURED, "tea"), EndSlot(), w), Make("brew"), w)
    assert counter(state, w) is None and state.ledger[0].set_aside is False
    handed = apply(state, HandOver("d_three"), w)
    assert handed.results == (("d_three", "cured_a"), ("r_d_three", "seen"))
    assert apply(handed, EndSlot(), w).results == handed.results


def test_hand_over_goes_over_the_wire_and_a_log_with_it_replays_exactly() -> None:
    assert to_wire(HandOver("d_three")) == ("hand_over", {"visit": "d_three"})
    assert from_wire("hand_over", {"visit": "d_three"}) == HandOver("d_three")
    w = s.world(((1, b.day_of(["d_three", "t_one"])),), tea=0)
    log = [CURED, Next(), EndSlot(), Make("brew"), HandOver("d_three")]
    state = new_game(3, w)
    for command in log:
        state = apply(state, command, w)
    assert replay(3, [from_wire(*to_wire(c)) for c in log], w) == state
    assert state.stock == (("eel", 1), ("salt", 1))
