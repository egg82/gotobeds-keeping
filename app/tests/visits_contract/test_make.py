"""Make: a known recipe at the front counter, for its stated hours, from stock; a kept input makes nothing.
Its refusals: `make_contract/test_make.py`."""
import pytest

from gotobeds_app.engine import (EndSlot, Make, Refused, State, WaitFor, World, apply, from_wire, makeable, new_game,
                                 replay, stopped, to_wire)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

QUIET = ((1, b.day_of()),)


def afternoon(salt: int = 3) -> tuple[World, State]:
    w = s.world(QUIET, salt=salt)
    return w, b.place(w, 1, "afternoon")


def test_a_kept_input_makes_nothing_keeps_the_kept_input_and_still_uses_the_rest() -> None:
    w = s.world(QUIET)
    before = b.place(w, 2, "morning")  # pickle is known: making it ahead holds no slot, so the day is placed, not reached
    after = apply(before, Make("pickle"), w)
    assert after.stock == (("eel", 1), ("salt", 2), ("tea", 9))
    assert after.held("brine") == 0
    assert after.hours_left == before.hours_left - 1
    assert stopped(w, next(r for r in w.content.recipes if r.id == "pickle"))
    assert not stopped(w, next(r for r in w.content.recipes if r.id == "brew"))


def test_makeable_lists_exactly_what_make_accepts_in_data_order() -> None:
    w, state = afternoon()
    assert [r.id for r in makeable(state, w)] == ["brew"]
    assert [r.id for r in makeable(apply(state, Make("brew"), w), w)] == []  # hours left 2, salt 1
    assert makeable(b.place(w, 1, "morning"), w) == ()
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
