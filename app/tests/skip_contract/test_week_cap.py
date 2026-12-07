"""The week cap: no command before Martinmas passes more than seven days without play. The check goes red on a planted
eight-day pass, stays quiet at seven and after Martinmas, and no gap between the shipped played days before the ending
day needs more than seven."""
from dataclasses import replace

from gotobeds_app.engine import new_game
from gotobeds_app.sim.violation import PASS_OVER_WEEK
from gotobeds_app.sim.story.week_cap import WEEK, check_pass
from tests.sim_contract.lib import library

ENDING_DAY = 284


def _pass(start: int, length: int) -> list[str]:
    world = library().world()
    before = replace(new_game(1, world), day=start)
    return [v.invariant for v in check_pass(before, replace(before, day=start + length + 1), world)]


def test_a_pass_of_eight_days_before_martinmas_goes_red_and_seven_does_not() -> None:
    assert _pass(96, WEEK + 1) == [PASS_OVER_WEEK]
    assert _pass(96, WEEK) == []
    assert _pass(ENDING_DAY - WEEK - 2, WEEK + 1) == [PASS_OVER_WEEK], "a pass landing on the ending day counts"


def test_the_winter_after_martinmas_is_one_pass() -> None:
    assert _pass(ENDING_DAY, 120) == []


def test_no_gap_between_the_shipped_played_days_before_the_ending_day_runs_past_a_week() -> None:
    days = [d.day for d in library().content.days.played if d.day <= ENDING_DAY]
    gaps = [(a, b - a - 1) for a, b in zip(days, days[1:]) if b - a - 1 > WEEK]
    assert len(days) > 30 and gaps == []
