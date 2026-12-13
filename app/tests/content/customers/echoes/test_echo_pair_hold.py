"""A pool echo held off an echo-pair day that reads its visit (docs/decisions/counter.md, "An ordinary customer let down is
echoed"): day 12's pair reads Amos's and Ivy's chilblains visits, so their pool echoes wait past it, inside a window of
as many played days, while Amos's other visits still echo there."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.engine.counter.lapsing.pool_echo import QUIET, held, pool_state
from gotobeds_app.services import shipped

PAIR = 12
SINCE = 9
"""Turned away on day 9: the played days after it are 12, 16, 19, 23, 25, 26, and the window is four of them."""


@cache
def _world() -> engine.World:
    return shipped().world()


def _down(visit: str, day: int) -> engine.State:
    return replace(engine.new_game(1, _world()), day=day, let_down=((visit, "left", SINCE),))


def _on(visit: str, day: int) -> str:
    return pool_state(_down(visit, day), _world(), "amos")


def test_an_echo_of_another_amos_visit_lands_on_the_pair_day() -> None:
    assert _world().content.played_by_day[PAIR].echo_pair
    assert [_on("amos_ache_stiff", d) for d in (PAIR, 23, 25)] == ["left", "left", QUIET]


def test_a_left_echo_of_the_chilblains_visit_waits_past_the_pair_day_in_a_window_as_long() -> None:
    assert [_on("amos_hands_chilblains", d) for d in (PAIR, 16, 25, 26)] == [QUIET, "left", "left", QUIET]


def test_passing_the_pair_day_names_the_echo_held_off_it_and_no_other() -> None:
    world = _world()
    chilblains = held(_down("amos_hands_chilblains", SINCE), _down("amos_hands_chilblains", 16), world)
    assert chilblains == (("amos_hands_chilblains", "left", PAIR),)
    assert held(_down("amos_hands_chilblains", 16), _down("amos_hands_chilblains", 19), world) == ()
    assert held(_down("amos_ache_stiff", SINCE), _down("amos_ache_stiff", 16), world) == ()
