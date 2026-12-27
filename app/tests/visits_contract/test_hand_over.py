"""Serve and HandOver: a diagnosis whose outcome names `hands_over` leaves the visit owed on the ledger, and HandOver
later gives the remedy from stock and concludes it. Fixtures: `stocked.py`. The plain hand-over and its
refusals: `make_contract/test_hand_over.py`."""

from gotobeds_app.engine import (EndSlot, HandOver, Make, Next, Open, Serve, Wait, apply, counter, from_wire, new_game,
                                 owed, replay, to_wire)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED = Serve("d_three", "c1", "r1")  # cured_a: owes tea


def test_a_serve_at_the_counter_with_the_remedy_on_the_shelf_hands_it_over_at_once() -> None:
    w = s.world()
    before = new_game(1, w)
    after = apply(before, CURED, w)
    assert after.ledger == () and after.results == (("d_three", "cured_a"),)
    assert after.held("tea") == before.held("tea") - 1 and counter(after, w) == "s_one"


def test_serving_a_commission_from_the_wall_keeps_its_due_day_and_its_place() -> None:
    w = s.world(((1, b.day_of(["d_one", "d_three"])),))
    state = apply(apply(new_game(1, w), Next(), w), Next(), w)
    assert [(o.visit, o.due) for o in state.ledger] == [("d_one", 2), ("d_three", 4)]
    state = apply(apply(state, EndSlot(), w), CURED, w)  # tea on the shelf, but he is not at the counter
    assert state.ledger == (Open("d_one", 2), Open("d_three", 4, "tea", "cured_a"))


def test_handing_over_to_a_villager_whose_scene_is_at_the_counter_ends_the_scene() -> None:
    w = s.world()
    state = apply(b.owing(new_game(1, w), w, CURED, "tea"), Wait(b.hours("morning")), w)
    assert counter(state, w) == "s_one" and "wilf" in next(x for x in w.content.scenes if x.id == "s_one").cast
    handed = apply(state, HandOver("d_three"), w)
    assert handed.results == (("d_three", "cured_a"), ("s_one", "seen"))
    assert (handed.hours_left, handed.beat) == (0, state.beat + 1)
    assert owed(state, "d_three") is not None and owed(handed, "d_three") is None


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
