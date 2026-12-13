"""Nan's linctus, made for her on day 9, leaves the shelf when she comes for it on day 33 (#1100)."""
import pytest

from gotobeds_app.engine import EndSlot, Make, Next, Refused, State, apply, counter, new_game
from gotobeds_app.engine.stock import put
from gotobeds_app.services import shipped

from tests.guided import unheld

WORLD = shipped().world()


def _walk_to(state: State, stop: str, day: int) -> State:
    """`state` played with `Next` and `EndSlot` until `stop` is at the counter on `day`, or past `day`."""
    for _ in range(5000):
        beat = counter(state, WORLD)
        if state.day > day or (beat == stop and state.day == day):
            return state
        try:
            state = apply(state, unheld(state, WORLD, Next() if beat is not None else EndSlot()), WORLD)
        except Refused:
            state = apply(state, unheld(state, WORLD, Next()), WORLD)
    raise RuntimeError("never reached")


def _linctus_made_on_day_nine() -> State:
    state = _walk_to(new_game(1, WORLD), "nan_in_for_linctus", 9)
    state = apply(state, Next(), WORLD)
    return apply(put(state, (("sage", 1),)), Make("linctus"), WORLD)


@pytest.mark.xfail(strict=True, reason="#1100: Nan comes for her linctus on day 33 and nothing takes it")
def test_linctus_made_before_day_33_leaves_the_shelf_when_nan_comes_for_it() -> None:
    state = _linctus_made_on_day_nine()
    assert state.held("linctus") == 1
    seen = _walk_to(state, "nan_in_sitting", 33)
    after = apply(seen, Next(), WORLD)
    assert after.results[-1][0] == "nan_in_sitting" and after.held("linctus") == 0
