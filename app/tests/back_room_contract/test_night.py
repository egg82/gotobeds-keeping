"""The night's work (`back_room/night.py`): a commission owed a threading is done at night, taking the night's hours and
the next keeping's price; its refusals come in the documented order, a slack ring costs nothing, and the listing the
page offers says what `Thread` then does."""
import pytest

from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, Command, Refused, Serve, State, Thread, Wait, World, apply, from_wire, keeping_price, new_game,
    keepings_paid, night_work, to_wire, years_spent,
)
from gotobeds_app.engine import content_from_data
from tests.back_room_contract.build import Case, Keeping, content_data, world
from tests.visits_contract.build import calendar
from tests.visits_contract.build import refusal, to_slot

RING = ("a", "b", "c")


def renewing(w: World) -> State:
    return apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)


def test_a_serve_whose_reply_works_a_ring_leaves_the_visit_owed_that_threading() -> None:
    s = renewing(world())
    [entry] = s.ledger
    assert (entry.visit, entry.due, entry.owes, entry.outcome, entry.works) == ("v_pat", 3, None, "o_renew", "r")
    assert s.results == () and s.workings == ()


def test_threading_at_night_pays_a_keeping_spends_the_night_and_concludes_the_visit() -> None:
    w = world()
    night = to_slot(renewing(w), w, 1, "night")
    after = apply(night, Thread("v_pat", RING), w)
    assert (keepings_paid(after), years_spent(after, w), after.hours_left) == (1, keeping_price(night), night.hours_left - NIGHT_WORK_HOURS)
    assert [o.visit for o in after.ledger] == ["v_reg"] and after.results[-1] == ("v_pat", "o_kept")


def test_thread_refusals_come_in_order_and_change_nothing() -> None:
    w = world()
    s = renewing(w)
    assert refusal(new_game(1, w), Thread("v_pat", RING), w) == "no_night_work"
    assert refusal(s, Thread("v_reg", RING), w) == "no_night_work"
    assert refusal(s, Thread("v_pat", RING), w) == "not_night"
    night = to_slot(s, w, 1, "night")
    assert refusal(apply(night, Wait(1), w), Thread("v_pat", RING), w) == "not_enough_hours"
    assert refusal(night, Thread("v_pat", ("a", "z", "c")), w) == "unknown_charm"
    assert refusal(night, Thread("v_pat", ("a", "b")), w) == "incomplete_plan"
    assert refusal(night, Thread("v_pat", ("c", "b", "a")), w) == "slack"


def test_a_thread_owed_promise_cannot_be_served_or_handed_over() -> None:
    w = world()
    s = renewing(w)
    assert refusal(s, Serve("v_pat", "c1", "real"), w) == "already_owed"
    assert refusal(s, from_wire("hand_over", {"visit": "v_pat"}), w) == "not_owed"


def test_the_listing_shows_the_price_and_refusal_thread_then_meets() -> None:
    w = world()
    s = renewing(w)
    [day] = night_work(s, w)
    assert (day.visit, day.ring, day.threading, day.due, day.hours, day.years, day.refused) == (
        "v_pat", "r", "k", 3, NIGHT_WORK_HOURS, 3, "not_night")
    night = to_slot(s, w, 1, "night")
    [ready] = night_work(night, w)
    assert ready.refused is None
    assert years_spent(apply(night, Thread("v_pat", RING), w), w) - years_spent(night, w) == ready.years
    assert night_work(new_game(1, w), w) == ()


@pytest.mark.parametrize("command", [Thread("v", ("a", "b")), Thread("v", ())])
def test_thread_round_trips_its_wire_form(command: Command) -> None:
    assert from_wire(*to_wire(command)) == command
    assert to_wire(command)[0] == "thread"


@pytest.mark.parametrize("payload", [
    {"visit": "v"}, {"visit": "v", "charms": "abc"}, {"visit": "v", "charms": ["a", 1]}, {"visit": 1, "charms": []},
    {"visit": "v", "charms": [], "extra": 1},
])
def test_a_bad_thread_payload_is_refused(payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as e:
        from_wire("thread", payload)
    assert e.value.reason == "bad_payload"


def test_a_threading_concludes_as_a_hand_over_does_and_pays_what_its_reply_pays() -> None:
    data = content_data()
    data["ingredients"] = [{"id": "herb", "name": "Herb", "from": [{"kind": "herb_bed"}], "source": "draft"}]
    data["visits"][0]["on_outcome"]["o_renew"]["pays"] = {"herb": 2}
    w = World(calendar(), content_from_data(data), {"case": Case()}, {"k": Keeping()})
    night = to_slot(renewing(w), w, 1, "night")
    assert night.held("herb") == 0
    assert apply(night, Thread("v_pat", RING), w).held("herb") == 2
