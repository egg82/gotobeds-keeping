"""Every break day's week shows a mark in every density run (`sim/story/marks.py`, design ruling on #782): the check goes
red on a break week with no mark, stays quiet when the week has one or the run never played the day, and the shipped break
days are the played days that place nothing but customers."""
from gotobeds_app.services import shipped
from gotobeds_app.sim.story.marks import Density, bare_breaks, break_days, density_failures
from gotobeds_app.sim.violation import MARK_DENSITY

BREAK = 97
"""Saturday 9 May; its ISO week runs Monday 4 to Sunday 10 May, days 93 to 99."""


def test_a_break_week_with_no_mark_is_bare_and_one_with_a_mark_is_not() -> None:
    cal = shipped().calendar
    assert bare_breaks(cal, [BREAK], [BREAK], []) == [BREAK]
    assert bare_breaks(cal, [BREAK], [BREAK], [93]) == []
    assert bare_breaks(cal, [BREAK], [BREAK], [100]) == [BREAK], "a mark the week after does not count"
    assert bare_breaks(cal, [BREAK], [89], []) == [], "a break day the run never played asks for nothing"


def test_a_bare_break_week_fails_whatever_the_floor() -> None:
    bare = density_failures([Density("a", 1, 9, 3, 3, (BREAK,))], {"a": 3})
    assert [f.violation.invariant for f in bare] == [MARK_DENSITY] and str(BREAK) in bare[0].violation.detail
    assert density_failures([Density("a", 1, 9, 3, 3)], {"a": 3}) == []


def test_the_shipped_break_days_are_the_seventeen_placed_for_the_week_cap() -> None:
    days = break_days(shipped())
    assert len(days) == 17 and min(days) == BREAK and max(days) == 269
