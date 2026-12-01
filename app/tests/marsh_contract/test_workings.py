"""What the marsh's hold reads (`State.workings`): a forgetting and a releasing are recorded by the night they were done,
a stay-up is not a working and records nothing, and a forgetting with nothing to forget records nothing either."""
from dataclasses import replace

from gotobeds_app.engine import StayUp, Unthread, apply, forget, keepings_paid, new_game
from tests.back_room_contract.test_release import WHOLE, owed, world
from tests.visits_contract.build import to_slot


def test_a_forgetting_is_recorded_as_a_working_on_its_night_and_costs_no_years() -> None:
    state = replace(new_game(1, world()), made=(("r", 2),), last_made=("r",))
    gone = forget(state)
    assert gone.workings == ((state.day, "forgetting"),) and keepings_paid(gone) == 0
    bare = new_game(1, world())
    assert forget(bare).workings == ()


def test_a_releasing_is_recorded_on_its_night() -> None:
    w = world()
    night = owed(w)
    after = apply(night, Unthread("v_pat", WHOLE), w)
    assert after.workings == (*night.workings, (night.day, "releasing"))


def test_staying_up_is_not_a_working() -> None:
    w = world()
    night = to_slot(new_game(1, w), w, 1, "night")
    after = apply(night, StayUp(), w)
    assert after.workings == night.workings and after.slept == (2,)
