"""The counter: a played day's beats come one at a time, in data order, per slot; the beat count resets on entering any
slot; a day that is not played has no beats."""
import pytest

from gotobeds_app.engine import EndSlot, Next, State, Wait, World, apply, counter, new_game

from tests.visits_contract import build as b


def walk(state: State, w: World) -> tuple[list[str], State]:
    """The beat ids at the counter, taking Next until it is empty."""
    seen: list[str] = []
    while (beat := counter(state, w)) is not None:
        seen.append(beat)
        state = apply(state, Next(), w)
    return seen, state


def test_a_new_game_starts_with_nothing_behind_and_nothing_recorded() -> None:
    state = b.start(b.standard())
    assert (state.beat, state.ledger, state.results) == (0, (), ())


def test_the_counter_is_the_first_beat_of_the_morning() -> None:
    w = b.standard()
    assert counter(b.start(w), w) == "d_three"


def test_morning_beats_come_in_data_order() -> None:
    w = b.standard()
    seen, state = walk(b.start(w), w)
    assert seen == ["d_three", "s_one", "t_one", "d_free"]
    assert counter(state, w) is None


@pytest.mark.parametrize("order", [["d_three", "s_one", "t_one"], ["t_one", "s_one", "d_three"], ["s_one", "d_three"]])
def test_the_order_is_the_data_order_not_an_id_or_kind_order(order: list[str]) -> None:
    w = b.world([(1, b.day_of(order))])
    assert walk(b.start(w), w)[0] == order


def test_next_advances_the_beat_count_by_one() -> None:
    w = b.standard()
    state = b.start(w)
    for expected in range(1, 5):
        state = apply(state, Next(), w)
        assert state.beat == expected


def test_each_slot_has_its_own_beats() -> None:
    w = b.standard()
    state = b.start(w)
    assert walk(state, w)[0] == ["d_three", "s_one", "t_one", "d_free"]
    afternoon = b.to_slot(state, w, 1, "afternoon")
    assert walk(afternoon, w)[0] == ["d_one", "d_two"]
    night = b.to_slot(afternoon, w, 1, "night")
    assert walk(night, w)[0] == ["s_two", "t_two"]


@pytest.mark.parametrize("consumed", [0, 1, 3, 4])
def test_the_beat_count_is_zero_on_entering_any_slot(consumed: int) -> None:
    w = b.standard()
    state = b.start(w)
    for _ in range(consumed):
        state = apply(state, Next(), w)
    assert state.beat == consumed
    assert apply(state, EndSlot(), w).beat == 0


def test_the_beat_count_is_zero_on_entering_every_slot_of_every_day() -> None:
    w = b.standard()
    state = b.start(w)
    for _ in range(9):
        state = apply(state, Next(), w) if counter(state, w) else state
        state = apply(state, EndSlot(), w)
        assert state.beat == 0


def test_wait_leaves_the_beat_and_the_counter_alone() -> None:
    w = b.standard()
    state = apply(apply(b.start(w), Next(), w), Next(), w)
    after = apply(state, Wait(2), w)
    assert (after.beat, counter(after, w)) == (2, "t_one")


def test_a_slot_with_no_beats_has_an_empty_counter_though_the_day_is_played() -> None:
    w = b.world([(1, b.day_of(["s_one"], [], ["s_two"]))])
    afternoon = b.to_slot(b.start(w), w, 1, "afternoon")
    assert counter(afternoon, w) is None


def test_a_day_that_is_not_played_has_no_beats_in_any_slot() -> None:
    w = b.standard()
    state = b.to_slot(b.start(w), w, 2, "morning")
    for slot in ("morning", "afternoon", "night"):
        state = b.to_slot(state, w, 2, slot)
        assert counter(state, w) is None
        assert b.refusal(state, Next(), w) == "nothing_here"


def test_only_the_played_day_of_the_state_gives_beats() -> None:
    w = b.standard()
    day3 = b.to_slot(b.start(w), w, 3, "morning")
    assert walk(day3, w)[0] == ["t_two", "d_alt"]
    day4 = b.to_slot(day3, w, 4, "morning")
    assert counter(day4, w) is None


def test_a_later_played_day_is_not_brought_forward() -> None:
    w = b.world([(3, b.day_of(["s_one"]))])
    assert counter(b.start(w), w) is None


def test_the_same_beat_may_be_placed_on_two_days() -> None:
    w = b.world([(1, b.day_of(["s_one"])), (2, b.day_of(["s_one"]))])
    state = b.to_slot(b.start(w), w, 2, "morning")
    assert counter(state, w) == "s_one"


def test_the_counter_is_a_pure_read() -> None:
    w = b.standard()
    state = b.start(w)
    assert counter(state, w) == counter(state, w) == "d_three"
    assert state == new_game(1, w)
