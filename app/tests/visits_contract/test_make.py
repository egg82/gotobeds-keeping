"""Make: a known recipe at the front counter, for its stated hours, from stock; a kept input makes nothing."""
import pytest

from gotobeds_app.engine import (EndSlot, Make, Refused, State, Wait, WaitFor, World, apply, from_wire, makeable, new_game,
                                 replay, stopped, to_wire)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

QUIET = ((1, b.day_of()),)


def afternoon(salt: int = 3) -> tuple[World, State]:
    w = s.world(QUIET, salt=salt)
    return w, apply(new_game(1, w), EndSlot(), w)


def test_new_game_stocks_every_on_hand_sorted_by_id_and_drops_zeroes() -> None:
    state = new_game(1, s.world())
    assert state.stock == (("eel", 1), ("salt", 3), ("tea", 9))
    assert (state.held("salt"), state.held("brine"), state.held("nothing")) == (3, 0, 0)


def test_making_spends_its_hours_takes_its_inputs_and_adds_one_remedy() -> None:
    w, before = afternoon()
    after = apply(before, Make("brew"), w)
    assert after.hours_left == before.hours_left - 2
    assert after.stock == (("eel", 1), ("salt", 1), ("tea", 10))
    assert (after.turn, after.slot, after.results, after.ledger) == (before.turn + 1, before.slot, (), ())


def test_a_kept_input_makes_nothing_keeps_the_kept_input_and_still_uses_the_rest() -> None:
    w = s.world(QUIET)
    before = apply(new_game(1, w), WaitFor("tue"), w)
    assert before.day == 2
    after = apply(before, Make("pickle"), w)
    assert after.stock == (("eel", 1), ("salt", 2), ("tea", 9))
    assert after.held("brine") == 0
    assert after.hours_left == before.hours_left - 1
    assert stopped(w, next(r for r in w.content.recipes if r.id == "pickle"))
    assert not stopped(w, next(r for r in w.content.recipes if r.id == "brew"))


@pytest.mark.parametrize("recipe", ["nothing", "", "pickle"])
def test_an_unknown_or_not_yet_known_recipe_is_unknown_recipe(recipe: str) -> None:
    w, state = afternoon()
    assert b.refusal(state, Make(recipe), w) == "unknown_recipe"


def test_a_recipe_is_not_known_before_its_slot_and_is_known_after() -> None:
    w = s.world(QUIET)
    morning = new_game(1, w)
    assert b.refusal(morning, Make("brew"), w) == "unknown_recipe"
    later = apply(apply(apply(morning, EndSlot(), w), EndSlot(), w), EndSlot(), w)
    assert (later.day, later.slot.value) == (2, "morning")
    assert apply(later, Make("brew"), w).held("tea") == 10


def test_the_night_is_wrong_slot_even_for_a_recipe_known_then() -> None:
    w, state = afternoon()
    night = apply(state, EndSlot(), w)
    assert b.refusal(night, Make("late"), w) == "wrong_slot"
    assert b.refusal(night, Make("brew"), w) == "wrong_slot"


def test_unknown_recipe_comes_before_wrong_slot() -> None:
    w, state = afternoon()
    assert b.refusal(apply(state, EndSlot(), w), Make("pickle"), w) == "unknown_recipe"


def test_too_few_hours_is_not_enough_hours_and_comes_before_not_in_stock() -> None:
    w, state = afternoon(salt=0)
    short = apply(state, Wait(b.hours("afternoon") - 1), w)
    assert b.refusal(short, Make("brew"), w) == "not_enough_hours"
    assert b.refusal(state, Make("brew"), w) == "not_in_stock"


def test_a_closed_slot_is_slot_closed() -> None:
    w = s.world(QUIET)
    closed = apply(apply(new_game(1, w), WaitFor("thu"), w), EndSlot(), w)
    assert (closed.day, closed.slot.value, closed.hours_left) == (4, "afternoon", 0)
    assert b.refusal(closed, Make("brew"), w) == "slot_closed"


def test_too_little_of_an_input_is_not_in_stock_and_changes_nothing() -> None:
    w, state = afternoon(salt=1)
    snapshot = repr(state)
    assert b.refusal(state, Make("brew"), w) == "not_in_stock"
    assert repr(state) == snapshot


def test_making_until_the_stock_runs_out() -> None:
    w, state = afternoon(salt=4)
    state = apply(apply(state, Make("brew"), w), Make("brew"), w)
    assert (state.held("salt"), state.held("tea"), state.hours_left) == (0, 11, 0)


def test_makeable_lists_exactly_what_make_accepts_in_data_order() -> None:
    w, state = afternoon()
    assert [r.id for r in makeable(state, w)] == ["brew"]
    assert [r.id for r in makeable(apply(state, Make("brew"), w), w)] == []  # hours left 2, salt 1
    assert makeable(new_game(1, w), w) == ()
    day_two = apply(new_game(1, w), WaitFor("tue"), w)
    assert [r.id for r in makeable(day_two, w)] == ["brew", "pickle", "late"]  # late: known since last night


def test_make_goes_over_the_wire_and_back() -> None:
    assert to_wire(Make("brew")) == ("make", {"recipe": "brew"})
    assert from_wire("make", {"recipe": "brew"}) == Make("brew")
    payloads: list[dict[str, object]] = [{}, {"recipe": 3}, {"recipe": "brew", "x": 1}]
    for payload in payloads:
        with pytest.raises(Refused) as raised:
            from_wire("make", payload)
        assert raised.value.reason == "bad_payload"


def test_a_log_with_makes_replays_to_the_same_state() -> None:
    w = s.world(QUIET)
    log = [EndSlot(), Make("brew"), WaitFor("tue"), Make("pickle")]
    played = new_game(7, w)
    for command in log:
        played = apply(played, command, w)
    assert replay(7, log, w) == played
    assert replay(7, [from_wire(*to_wire(c)) for c in log], w) == played
    assert played.stock == (("eel", 1), ("tea", 10))
