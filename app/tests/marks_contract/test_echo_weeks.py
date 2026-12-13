"""Every break day's week shows a mark in every checked run (`sim/story/echo_weeks.py`, design ruling on #782): the check
goes red on a break week with no mark, stays quiet when the week has one or the run never played the day, and the shipped
break days are the eighteen placed for the week cap, each with its week's echo."""
from dataclasses import replace

from gotobeds_app.engine import Slot, new_game, read_when
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.story.echo_weeks import bare_echoes, echo_pairs, check_echo_weeks
from gotobeds_app.sim.violation import ECHO_WEEK_UNMARKED

BREAK = 96
"""Friday 8 May; its ISO week runs Monday 4 to Sunday 10 May, days 93 to 99."""


def test_a_break_week_with_no_mark_is_bare_and_one_with_a_mark_is_not() -> None:
    cal = shipped().calendar
    assert bare_echoes(cal, [BREAK], [BREAK], []) == [BREAK]
    assert bare_echoes(cal, [BREAK], [BREAK], [93]) == []
    assert bare_echoes(cal, [BREAK], [BREAK], [100]) == [BREAK], "a mark the week after does not count"
    assert bare_echoes(cal, [BREAK], [89], []) == [], "a break day the run never played asks for nothing"


def test_a_run_past_a_echo_pair_with_no_mark_fails_and_one_with_its_echo_does_not() -> None:
    lib = shipped()
    state = replace(new_game(1, lib.world()), day=BREAK + 1)
    readout = Readout()
    readout.played_days.add(BREAK)
    assert [v.invariant for v in check_echo_weeks(lib, readout, state)] == [ECHO_WEEK_UNMARKED]
    readout.first_came[lib.content.played_by_day[BREAK].beats[Slot.MORNING][0]] = BREAK
    assert check_echo_weeks(lib, readout, state) == []
    assert check_echo_weeks(lib, Readout(), state) == [], "nothing played, nothing asked"


def test_the_shipped_echo_pairs_each_place_their_echo_pair() -> None:
    lib = shipped()
    days = echo_pairs(lib)
    assert len(days) == 18 and min(days) == 12 and max(days) == 268
    for d in lib.content.days.played:
        if d.day in days:
            first, second = list(d.beats.values())[0][:2]
            scenes = lib.content.scene_by_id
            when_first, when_second = read_when(lib.content, scenes[first]), read_when(lib.content, scenes[second])
            assert scenes[first].echo and scenes[second].echo and when_first and when_second and when_first.beat == when_second.beat
