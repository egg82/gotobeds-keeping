"""Ebba's figure on the causeway (`engine/marsh/figure.py`): her post from the workings, the window's view of it, and
the riding scenes that say where she is. The calendar is build.py's with fog every day but days 9 and 19, the
clear mornings; days 5, 9, 12, 19 and 22 are played."""
from dataclasses import replace

import pytest

from gotobeds_app.content.checks import check_content
from gotobeds_app.engine import (BACK_STEP, FAR_POST, NO_CONTENT, Days, Figure,
                                 PlayedDay, Riding, Scene, Slot, State, When, World, calendar_from_data, counter,
                                 post_on, seen_posts)
from tests.marsh_contract.build import calendar_data

FOG = {"id": "fog", "when": {"each_year": [{"from": "01-01", "to": "02-09"}, {"from": "02-11", "to": "02-19"},
                                          {"from": "02-21", "to": "12-31"}]}}
FIGURE = Figure("at_step", "passing", "jar", "draft")
POSTS = range(FAR_POST)


def played_day(day: int, *beats: str) -> PlayedDay:
    return PlayedDay(day, {Slot.MORNING: beats, Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")


def _told(scene: str, *posts: int) -> Scene:
    """One of Bryony's scenes, told once, while she is not wary, when the report due is at one of `posts`."""
    when = When(None, ("even", "close"), trust="bryony",
                also=(When(scene, ("unmet",)), When(None, tuple(str(p) for p in posts), hold="report")))
    return Scene(scene, ("bryony",), (), "draft", when=when)


def _scenes() -> tuple[Scene, ...]:
    reports = tuple(_told(f"post_{p}", p) for p in POSTS)
    return (Scene("placed", (), (), "draft"), Scene("at_step", (), (), "draft"), *reports, _told("gauge", *POSTS))


def world(figure: Figure | None = FIGURE, played: tuple[PlayedDay, ...] | None = None, gauged: bool = False) -> World:
    data = calendar_data()
    data["weather"] = [FOG]
    days = played or (played_day(5, "placed"), played_day(9), played_day(12), played_day(19), played_day(22))
    riding = tuple(Riding(f"post_{p}") for p in reversed(POSTS)) + (Riding("gauge"),) * gauged
    return World(calendar_from_data(data), replace(NO_CONTENT, figure=figure, scenes=_scenes(), days=Days(days, (), riding)))


def on(day: int, *workings: tuple[int, str], slot: Slot = Slot.MORNING, trust: int = 0, beat: int = 0,
       results: tuple[tuple[str, str], ...] = ()) -> State:
    """A state on `day` with `beat` of the slot's beats behind the player."""
    return State(seed=0, day=day, slot=slot, hours_left=4, turn=0, beat=beat, workings=workings,
                 trust=(("bryony", trust),), results=results)


def nights(*days: int, kind: str = "keeping") -> tuple[tuple[int, str], ...]:
    return tuple((d, kind) for d in days)


def test_every_forbidden_working_counts_toward_a_post_and_releasings_never_do() -> None:
    assert post_on(on(30), 30) == FAR_POST
    assert post_on(on(30, (3, "keeping")), 30) == FAR_POST, "one working is not yet a post"
    assert post_on(on(30, (3, "keeping"), (4, "forgetting")), 30) == FAR_POST - 1
    assert post_on(on(30, (3, "keeping"), (4, "calling_back")), 30) == FAR_POST - 1, "a kind added later counts"
    assert post_on(on(30, *nights(3, 4, 5, 6, kind="releasing")), 30) == FAR_POST


def test_she_moves_only_overnight_and_stops_at_the_back_step() -> None:
    tonight = on(10, (9, "keeping"), (10, "keeping"))
    assert post_on(tonight, 10) == FAR_POST, "tonight's working moves her by tomorrow, never while today is seen"
    assert post_on(tonight, 11) == FAR_POST - 1
    assert post_on(on(40, *nights(*range(1, 30))), 40) == BACK_STEP


def test_the_window_shows_her_on_a_clear_day_in_daylight_only() -> None:
    w, moved = world(), nights(3, 4)
    assert seen_posts(on(9, *moved), w) == (FAR_POST - 1,)
    assert seen_posts(on(9, *moved, slot=Slot.AFTERNOON), w) == (FAR_POST - 1,)
    assert seen_posts(on(9, *moved, slot=Slot.NIGHT), w) == (), "night"
    assert seen_posts(on(12, *moved), w) == (), "fog"
    assert seen_posts(on(9, *nights(*range(1, 9), 1, 2, 3, 4, 5, 6)), w) == (), "the back step is out of its sight"


def test_bryony_reports_a_new_post_on_a_played_day_after_its_beats() -> None:
    w = world()
    assert counter(on(5), w) == "placed"
    assert counter(on(5, beat=1), w) is None, "nothing to report at the far post"
    moved = nights(1, 2)
    assert counter(on(5, *moved, beat=1), w) == "post_6"
    assert counter(on(6, *moved), w) is None, "not a played day"


def test_she_reports_once_and_never_while_wary() -> None:
    w, moved = world(), nights(1, 2)
    assert counter(on(5, *moved, trust=-1, beat=1), w) is None
    assert counter(on(5, *moved, beat=1, results=(("post_6", "seen"),)), w) is None
    assert counter(on(5, *moved, trust=5, beat=1), w) == "post_6", "trust rising later in the day brings it"


def test_the_window_showing_her_there_first_takes_the_report() -> None:
    w, moved = world(), nights(1, 2)
    assert counter(on(9, *moved), w) is None, "clear today: the window shows her"
    assert counter(on(12, *moved), w) is None, "shown on the clear morning of day 9"
    assert counter(on(12, *moved, (9, "keeping"), (10, "keeping")), w) == "post_5", "she moved after it"


def test_at_the_back_step_the_morning_opens_on_her_the_day_she_arrives_and_every_played_day_after() -> None:
    w, step = world(), nights(*range(1, 5), 1, 1, 1, 2, 2, 2, 3, 3, 3, 4)
    assert post_on(on(5, *step), 5) == BACK_STEP
    assert counter(on(5, *step), w) == "at_step", "ahead of the placed beat, the day she arrives"
    assert counter(on(9, *step), w) == "at_step", "a played clear day: said with the empty causeway"
    assert counter(on(6, *step), w) is None, "a day nothing is placed on, after the one she arrived"
    assert counter(on(9, *step, beat=1), w) == "post_0", "the back step is never shown, so reported"
    assert counter(on(9, *step, slot=Slot.AFTERNOON), w) is None


@pytest.mark.xfail(strict=True, reason="#948: after her arrival day the back-step line is put ahead of the placed beats")
def test_after_the_day_she_arrives_her_line_rides_after_the_mornings_own_beats() -> None:
    w = world(played=(played_day(5, "placed"), played_day(9, "placed")))
    step = nights(*range(1, 5), 1, 1, 1, 2, 2, 2, 3, 3, 3, 4)
    assert counter(on(5, *step), w) == "at_step", "the day she arrives it opens the morning"
    assert counter(on(9, *step), w) == "placed"
    assert counter(on(9, *step, beat=1), w) == "at_step", "riding along after the placed beat"
    assert counter(on(9, *step, beat=2), w) == "post_0", "and the back step's report after it"


def test_the_gauge_rides_right_after_a_report_once_and_never_alone() -> None:
    w, moved = world(gauged=True), nights(1, 2)
    assert counter(on(5, *moved, beat=1), w) == "post_6"
    assert counter(on(5, *moved, beat=2), w) == "gauge", "right after the report"
    assert counter(on(5, *moved, trust=-1, beat=1), w) is None, "not while she is wary"
    assert counter(on(5, *moved, beat=2, results=(("gauge", "seen"),)), w) is None, "once"
    assert counter(on(5, beat=1), w) is None, "she has not come nearer, so nothing rides"
    assert counter(on(12, *moved), w) is None, "the window took the report, so the gauge goes with it"
    step = nights(*range(1, 5), 1, 1, 1, 2, 2, 2, 3, 3, 3, 4)
    assert counter(on(9, *step, beat=FAR_POST + 1), w) == "gauge", "after the back step's report too"
    assert counter(on(5, *moved, beat=2), world()) is None, "no gauge riding, none comes"


def test_the_figure_is_checked_for_its_line_and_its_scene_counts_as_placed() -> None:
    w = world()
    problems = {(p.where, p.reason) for p in check_content(w.content, w.calendar, {})}
    assert ("figure.passing", "unknown_id") in problems, "the preview line is a line the content has"
    assert ("scenes[1]", "unplaced") not in problems, "at_step is placed by the figure"
    assert ("scenes[2]", "unplaced") not in problems, "a report is placed by the riding list"
    assert ("scenes[9]", "unplaced") in problems, "the gauge scene is placed only by being listed to ride"
