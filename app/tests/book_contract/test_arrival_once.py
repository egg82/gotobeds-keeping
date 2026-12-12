"""A villager's arrival lines play once in a game, not once a day: a customer let go on day N meets their villager, so
another beat of theirs on day N+3 opens with no second arrival (`sim/showings.py`, `State.customers`)."""
from dataclasses import replace

from gotobeds_app.engine import State, new_game
from gotobeds_app.engine.counter.visits import go
from gotobeds_app.sim.showings import Showings
from gotobeds_app.sim.violation import LINE_TWICE
from tests.sim_contract.lib import library

W = library().world()
CUSTOMER, SCENE = "hob_ache_stiff", "hob_cough_chesty"


def _at(state: State, beat: str, day: int) -> State:
    return replace(state, day=day, next_up=(beat,))


def _twice(showings: Showings, state: State) -> list[str]:
    return [v.detail for v in showings.record(state, W) if v.invariant == LINE_TWICE]


def test_a_customer_let_go_then_the_same_villagers_beat_three_days_on_plays_the_arrival_once() -> None:
    showings, start = Showings(), new_game(1, W)
    assert _twice(showings, _at(start, CUSTOMER, 10)) == []
    assert _twice(showings, _at(go(_at(start, CUSTOMER, 10), W, CUSTOMER), SCENE, 13)) == []


def test_the_same_arrival_a_second_time_on_a_later_day_is_caught() -> None:
    showings, start = Showings(), new_game(1, W)
    assert _twice(showings, _at(start, CUSTOMER, 10)) == []
    assert _twice(showings, _at(start, SCENE, 13)) == [
        f"day 13: arrival hob_arrives shown by {SCENE} and again, after {CUSTOMER}",
        f"day 13: arrival hob_greets shown by {SCENE} and again, after {CUSTOMER}"]
