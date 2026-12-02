"""Ebba's pace as shipped: a threshold per post, the workings counted together from the nights before the day, so the
posts are not an even number of workings apart."""
import pytest

from gotobeds_app.engine import BACK_STEP, FAR_POST, WORKINGS_TO_POST, Slot, State, post_on
from gotobeds_app.engine.marsh import figure


def _after(count: int, kind: str = "keeping") -> State:
    return State(seed=0, day=500, slot=Slot.MORNING, hours_left=4, turn=0, workings=tuple((d, kind) for d in range(1, count + 1)))


@pytest.fixture(autouse=True)
def shipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(figure, "WORKINGS_TO_POST", WORKINGS_TO_POST)


def test_she_reaches_each_post_on_its_own_count_and_not_a_working_before() -> None:
    for post, needed in zip(range(FAR_POST - 1, BACK_STEP - 1, -1), WORKINGS_TO_POST, strict=True):
        assert post_on(_after(needed - 1), 500) > post
        assert post_on(_after(needed), 500) == post


def test_she_stays_at_the_back_step_past_the_last_threshold_and_releasings_move_her_nowhere() -> None:
    assert post_on(_after(WORKINGS_TO_POST[-1] + 5), 500) == BACK_STEP
    assert post_on(_after(WORKINGS_TO_POST[-1], "releasing"), 500) == FAR_POST
