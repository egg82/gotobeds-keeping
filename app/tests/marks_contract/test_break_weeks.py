"""Every break day's week shows a mark in every checked run (`sim/story/break_weeks.py`, design ruling on #782): the check
goes red on a break week with no mark, stays quiet when the week has one or the run never played the day, and the shipped
break days are the seventeen placed for the week cap, each with its week's echo."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.story.break_weeks import bare_breaks, break_days, check_break_weeks
from gotobeds_app.sim.violation import BREAK_WEEK_UNMARKED
from gotobeds_app.engine import new_game

BREAK = 97
"""Saturday 9 May; its ISO week runs Monday 4 to Sunday 10 May, days 93 to 99."""


def test_a_break_week_with_no_mark_is_bare_and_one_with_a_mark_is_not() -> None:
    cal = shipped().calendar
    assert bare_breaks(cal, [BREAK], [BREAK], []) == [BREAK]
    assert bare_breaks(cal, [BREAK], [BREAK], [93]) == []
    assert bare_breaks(cal, [BREAK], [BREAK], [100]) == [BREAK], "a mark the week after does not count"
    assert bare_breaks(cal, [BREAK], [89], []) == [], "a break day the run never played asks for nothing"


def test_a_run_past_a_break_day_with_no_mark_fails_and_one_with_its_echo_does_not() -> None:
    lib = shipped()
    state = replace(new_game(1, lib.world()), day=BREAK + 1)
    readout = Readout()
    readout.played_days.add(BREAK)
    assert [v.invariant for v in check_break_weeks(lib, readout, state)] == [BREAK_WEEK_UNMARKED]
    readout.first_came[f"echo_break_{BREAK}a"] = BREAK
    assert check_break_weeks(lib, readout, state) == []
    assert check_break_weeks(lib, Readout(), state) == [], "nothing played, nothing asked"


def test_the_shipped_break_days_each_place_their_echo_pair() -> None:
    lib = shipped()
    days = break_days(lib)
    assert len(days) == 17 and min(days) == BREAK and max(days) == 269
    for d in lib.content.days.played:
        if d.day in days:
            assert list(d.beats.values())[0] == (f"echo_break_{d.day}a", f"echo_break_{d.day}b")
