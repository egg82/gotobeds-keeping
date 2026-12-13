"""What a regular's first case of the season does not say (#1087, `engine/standing/first_case.py`): a remedy with no dose
is never the season's reckoning, and the line is held on a morning the villager's let-down echo is due or has shown."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.lapsing.pool_echo import pool_state
from gotobeds_app.engine.standing.first_case import season_start
from tests.content.customers.test_pool_echoes import AMOS, FIRST, _do, _refused, _to_day
from tests.content.regulars.test_first_case import THAW, W, at, first_case, served, visit

OPEN = "amos_sleep_day_coming"
"""A winter and thaw visit of Amos's whose sleep tea wins and whose outcome alone says right."""


@pytest.mark.xfail(strict=True, reason="#1087: heartsease and rest have no dose, so they fill a dose line")
@pytest.mark.parametrize("ident", ["ivy_sleep_grief", "hob_sleep_wrong_hours"])
def test_a_remedy_with_no_dose_is_not_the_seasons_first_case(ident: str) -> None:
    after = served(at(THAW), ident, True)
    assert after.first_cases == ()
    assert first_case(after, W, visit(ident).villager) == "none"


def test_the_control_a_remedy_with_a_dose_is_the_seasons_first_case() -> None:
    after = served(at(THAW), OPEN, True)
    assert after.first_cases == (("amos", season_start(W, THAW), OPEN),)
    assert first_case(after, W, "amos") == "right"


def _morning_of_an_echo() -> engine.State:
    """Day 4, seed 6: Amos turned away on day one, so his echo is due this morning and has not shown, and Amos has been
    served a visit that went right."""
    state = _to_day(_refused(W), W, 4)
    assert engine.counter(state, W) != "echo_amos_left_1" and state.pool_echoes == ()
    return served(state, OPEN, True)


@pytest.mark.xfail(strict=True, reason="#1087: the first-case line plays before the echo, so it is held while one is due")
def test_the_line_is_held_on_a_morning_the_villagers_echo_is_due() -> None:
    state = _morning_of_an_echo()
    assert pool_state(state, W, "amos") == "left", "control: the echo is due"
    assert first_case(state, W, "amos") == "none"


@pytest.mark.xfail(strict=True, reason="#1087: held after the echo shows too, for the rest of the morning")
def test_the_line_is_held_once_the_echo_has_shown_today() -> None:
    state = replace(_morning_of_an_echo(), pool_echoes=(("echo_amos_left_1", 4),))
    assert first_case(state, W, "amos") == "none"


def test_the_control_with_no_echo_due_the_line_reads() -> None:
    state = served(_do(engine.new_game(6, W), W, *FIRST), OPEN, True)
    assert AMOS not in {v for v, _, _ in state.let_down} and first_case(state, W, "amos") == "right"
