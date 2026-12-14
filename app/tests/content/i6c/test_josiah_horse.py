"""Josiah's bottle on the stable step (#1092): the horse's day-96 echo is its own, and on day 284 he says where the round
stands by what the bottle did."""
import pytest

from tests.content.i6c.walk import played

ROUND = {"josiah_stable_made": "echo_josiah_round_made", "josiah_stable_horse": "echo_josiah_round_horse",
         "left": "echo_josiah_round_left"}


def _bottle(result: str) -> tuple[tuple[str, str], ...]:
    return (("josiah_bottle", result),)


def test_the_horse_has_its_own_day_96_echo_and_the_made_bottle_keeps_the_old_one() -> None:
    seen = {r: [b for b in played(96, _bottle(r)) if b.startswith("echo_break_97")]
            for r in ("josiah_stable_made", "josiah_stable_horse", "left", "unmet")}
    assert seen == {"josiah_stable_made": ["echo_break_97a"], "josiah_stable_horse": ["echo_break_97c"],
                    "left": ["echo_break_97b"], "unmet": []}


@pytest.mark.parametrize("result", ROUND)
def test_on_day_284_josiah_stops_at_the_counter_and_says_his_round_for_that_result(result: str) -> None:
    ours = [b for b in played(284, _bottle(result)) if b.startswith("echo_josiah_round")]
    assert ours == ["echo_josiah_round_pass", ROUND[result]]


def test_a_bottle_never_answered_gets_no_round_echo() -> None:
    assert not [b for b in played(284, _bottle("unmet")) if b.startswith("echo_josiah_round")]
