"""The back room says work waits only when it does (#746): its greyed tap line is true at any moment, a refused owed
item is not night work, and staying up is offered only on a night with work that can be done tonight. Each from a real
state of the shipped content."""

import pytest

from gotobeds_app.api.views.introductions import introductions_view
from gotobeds_app.engine import EndSlot, Name, Refused, Serve, Slot, State, StayUp, Wait, apply, counter, new_game, night_work, stay_up_offer
from gotobeds_app.engine.counter.introduce import holds
from tests.guided import unheld
from tests.sim_contract.lib import library

VISIT = "wat_kit_renewal"


def owed_night() -> State:
    return _night(True)


def _night(owed: bool) -> State:
    """A night of the shipped content: with Kit's threading owed (one working's hours, as Wat leaves it) or with nothing owed."""
    world = library().world()
    state = apply(new_game(1, world), Name("Tester", "she", True), world)
    if owed:
        while counter(state, world) != VISIT:
            state = apply(state, unheld(state, world, EndSlot()), world)
        state = apply(state, Serve(VISIT, "keeping_slack", "renew"), world)
    while state.slot is not Slot.NIGHT:
        state = apply(state, unheld(state, world, EndSlot()), world)
    return state


def test_the_greyed_back_room_says_nothing_waits_whatever_the_moment() -> None:
    world = library().world()
    for state in (_night(False), _night(True)):
        [grey] = [g for g in introductions_view(state, world).greyed if g.points_at == "to_back_room"]
        assert grey.line == "Nothing waits in the back room yet."


def test_a_refused_owed_item_is_not_night_work() -> None:
    world = library().world()
    state = apply(_night(True), Wait(1), world)
    assert [w.refused for w in night_work(state, world)] == ["not_enough_hours"]
    assert not holds(state, world, "night_work")
    assert holds(_night(True), world, "night_work"), "work that can be done tonight still counts"


def test_staying_up_is_offered_only_on_a_night_with_work_to_do_tonight() -> None:
    world = library().world()
    assert stay_up_offer(_night(False), world) is None
    offer = stay_up_offer(_night(True), world)
    assert offer is not None and offer.refused is None


def test_staying_up_with_nothing_to_do_tonight_is_refused() -> None:
    world = library().world()
    with pytest.raises(Refused, match="no_work_tonight"):
        apply(_night(False), StayUp(), world)
