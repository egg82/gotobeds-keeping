"""The counter: a played day's beats come one at a time, in data order, per slot; a
day that is not played has no beats. The rest of the counter's rules run in `test_replay.py`'s random play."""
import pytest

from gotobeds_app.engine import Next, State, World, apply, counter

from tests.visits_contract import build as b


def walk(state: State, w: World) -> tuple[list[str], State]:
    """The beat ids at the counter, taking Next until it is empty."""
    seen: list[str] = []
    while (beat := counter(state, w)) is not None:
        seen.append(beat)
        state = apply(state, Next(), w)
    return seen, state


@pytest.mark.parametrize("order", [["d_three", "s_one", "t_one"], ["t_one", "s_one", "d_three"], ["s_one", "d_three"]])
def test_the_order_is_the_data_order_not_an_id_or_kind_order(order: list[str]) -> None:
    w = b.world([(1, b.day_of(order))])
    assert walk(b.start(w), w)[0] == order


def test_each_slot_has_its_own_beats() -> None:
    w = b.standard()
    state = b.start(w)
    assert walk(state, w)[0] == ["d_three", "s_one", "t_one", "d_free"]
    afternoon = b.to_slot(state, w, 1, "afternoon")
    assert walk(afternoon, w)[0] == ["d_one", "d_two"]
    night = b.to_slot(afternoon, w, 1, "night")
    assert walk(night, w)[0] == ["s_two", "t_two"]


def test_only_the_played_day_of_the_state_gives_beats() -> None:
    w = b.standard()
    day3 = b.to_slot(b.start(w), w, 3, "morning")
    assert walk(day3, w)[0] == ["t_two", "d_alt"]
    day4 = b.to_slot(day3, w, 4, "morning")
    assert counter(day4, w) is None


def test_the_same_beat_may_be_placed_on_two_days() -> None:
    w = b.world([(1, b.day_of(["s_one"])), (2, b.day_of(["s_one"]))])
    state = b.to_slot(b.start(w), w, 2, "morning")
    assert counter(state, w) == "s_one"
