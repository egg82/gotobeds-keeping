"""Staying up (`back_room/stay_up.py`) and the memories a forgetting would spend (`standing/costs.py`): a sleepless
night buys another night's hours and costs tomorrow's morning, stated before the player commits."""

from dataclasses import replace

import pytest

from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, Next, Serve, Slot, State, StayUp, Unthread, World, apply, counter, from_wire, is_shut,
    mornings_slept, new_game, release_work, sleep_band, stay_up_offer, to_wire,
)
from gotobeds_app.engine.state import Open
from tests.back_room_contract import test_release
from tests.back_room_contract.build import Keeping
from tests.back_room_contract.build import world as threading_world
from tests.back_room_contract.test_release import WHOLE
from tests.visits_contract.build import refusal, to_slot


def world() -> World:
    return replace(test_release.world(), keepings={"k": Keeping()})


def owed(w: World) -> State:
    """The releasing's night, with a threading owed too: staying up needs work besides a releasing (#974)."""
    s = test_release.owed(w)
    return replace(s, ledger=(*s.ledger, Open("v_reg", 3, works="r")))


def night():
    w = world()
    return w, owed(w)


def test_the_offer_states_the_hours_and_the_morning_before_the_player_commits() -> None:
    w, s = night()
    offer = stay_up_offer(s, w)
    assert offer is not None
    assert (offer.hours, offer.sleeps, offer.later, offer.refused) == (NIGHT_WORK_HOURS, 2, ("v_reg",), None)
    assert stay_up_offer(new_game(1, w), w) is None


def test_staying_up_buys_a_night_of_hours_and_sleeps_through_the_next_morning() -> None:
    w, s = night()
    after = apply(s, StayUp(), w)
    assert after.hours_left == s.hours_left + NIGHT_WORK_HOURS
    assert after.slept == (2,) and mornings_slept(after) == 1
    assert is_shut(after, w, 2, Slot.MORNING) and not is_shut(after, w, 2, Slot.AFTERNOON)


def test_the_extra_hours_are_spent_one_working_at_a_time_and_the_visitor_comes_in_the_afternoon() -> None:
    w = world()
    s = apply(owed(w), StayUp(), w)
    assert s.hours_left == 2 * NIGHT_WORK_HOURS
    after = apply(s, from_wire("end_slot", {}), w)
    assert (after.day, after.slot) == (2, Slot.AFTERNOON) and counter(after, w) == "v_reg"
    assert apply(after, Next(), w).ledger


def test_staying_up_is_refused_off_the_night_in_a_shut_night_and_twice() -> None:
    w, s = night()
    assert refusal(new_game(1, w), StayUp(), w) == "not_night"
    assert refusal(apply(s, StayUp(), w), StayUp(), w) == "already_asleep"
    assert refusal(apply(owed(w), Unthread("v_pat", WHOLE), w), StayUp(), w) == "already_asleep"
    offer = stay_up_offer(apply(s, StayUp(), w), w)
    assert offer is not None and offer.refused == "already_asleep"


def test_the_command_round_trips_on_the_wire() -> None:
    assert to_wire(StayUp()) == ("stay_up", {})
    assert from_wire("stay_up", {}) == StayUp()
    try:
        from_wire("stay_up", {"x": 1})
    except Exception as e:
        assert getattr(e, "reason", "") == "bad_payload"
    else:
        raise AssertionError("extra payload accepted")



def test_a_releasing_in_a_stayed_up_night_is_refused() -> None:
    w = world()
    stayed = apply(owed(w), StayUp(), w)
    assert refusal(stayed, Unthread("v_pat", WHOLE), w) == "already_asleep"
    [work] = release_work(stayed, w)
    assert work.refused == "already_asleep"


def test_the_sleep_spent_shows_in_bands() -> None:
    w = world()
    s = new_game(1, w)
    assert [sleep_band(replace(s, slept=tuple(range(n)))) for n in (0, 1, 2, 3, 5, 6, 9)] == [0, 1, 1, 2, 2, 3, 3]


def _releasing_only(hours: int):
    w = test_release.world()
    return w, replace(test_release.owed(w), hours_left=hours)


@pytest.mark.parametrize("hours", [0, NIGHT_WORK_HOURS - 1, NIGHT_WORK_HOURS])
def test_a_night_with_only_a_releasing_left_refuses_staying_up(hours: int) -> None:
    w, night = _releasing_only(hours)
    assert refusal(night, StayUp(), w) == "no_work_tonight"
    assert stay_up_offer(night, w) is None


@pytest.mark.parametrize("hours", [0, NIGHT_WORK_HOURS - 1, NIGHT_WORK_HOURS])
def test_a_night_with_a_threading_left_offers_staying_up(hours: int) -> None:
    w = threading_world()
    night = replace(to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night"), hours_left=hours)
    offer = stay_up_offer(night, w)
    assert offer is not None and offer.refused is None
    assert apply(night, StayUp(), w).hours_left == hours + NIGHT_WORK_HOURS
