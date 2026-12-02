"""When a remedy owed at the counter can first reach its villager, as the way's trust bound reads it
(`engine/passing/handed.py`): served at the counter, at once; served from the wall, only once one is set aside and the
next beat of theirs goes or they call back. Fixtures: `stocked.py` (d_three's `cured_a` hands over tea and meets the
real problem; `slept_a` meets the request and hands over nothing; every beat is Wilf's)."""
from gotobeds_app.engine import TRUST_FOR
from gotobeds_app.engine.passing.handed import gain_by

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

REAL, REQUEST = TRUST_FOR["real_problem"], TRUST_FOR["request"]


def gain(morning: list[str], at_counter: bool, before: tuple[int, int, int]) -> int:
    w = s.world(((1, b.day_of(morning, ["s_two"])),))
    visit = w.content.visit_by_id["d_three"]
    return gain_by(b.start(w), w, visit, visit.villager, (1, 0, 1), at_counter, before)


def test_served_at_the_counter_the_hand_over_counts_from_the_serve() -> None:
    assert gain(["d_three"], True, (1, 0, 1)) == REAL


def test_served_from_the_wall_it_counts_only_from_their_call_back_in_the_next_front_room_slot() -> None:
    assert gain(["d_three"], False, (1, 0, 9)) == REQUEST
    assert gain(["d_three"], False, (1, 1, 0)) == REAL


def test_served_from_the_wall_a_later_beat_of_theirs_that_slot_can_take_it_first() -> None:
    assert gain(["d_three", "s_one"], False, (1, 0, 1)) == REQUEST
    assert gain(["d_three", "s_one"], False, (1, 0, 2)) == REAL
