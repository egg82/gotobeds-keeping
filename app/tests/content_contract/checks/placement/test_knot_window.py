"""No daylight knot stands on a day a keeping is being taught (`content/placement/checks.py`, `_knots_apart`): the shipped
content passes, and the knot moved onto the day Gran's keeping is asked, or onto a later day inside its due window, goes red."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Problem
from gotobeds_app.content.placement.checks import check_placement
from gotobeds_app.engine import Content, PlayedDay, Slot
from gotobeds_app.services import shipped

KNOT, KEEPING = "wilf_knot", "bryony_keep_gran"


def _with_knot_on(content: Content, day: int) -> Content:
    played: list[PlayedDay] = []
    for d in content.days.played:
        beats = {s: tuple(b for b in ids if b != KNOT) for s, ids in d.beats.items()}
        if d.day == day:
            beats[Slot.AFTERNOON] = (*beats[Slot.AFTERNOON], KNOT)
        played.append(replace(d, beats=beats))
    return replace(content, days=replace(content.days, played=tuple(played)))


def _knot_problems(content: Content) -> list[Problem]:
    return [p for p in check_placement(content) if p.reason == "knot_in_keeping_window"]


def test_the_shipped_knots_stand_clear_of_every_keeping() -> None:
    content = shipped().content
    assert _knot_problems(content) == []
    day = {b: d.day for d in content.days.played for ids in d.beats.values() for b in ids}
    assert day[KNOT] < day[KEEPING], "control: the knot is placed, two days before the keeping it used to share a day with"


@pytest.mark.parametrize("day", [23, 25])
def test_a_knot_on_the_day_a_keeping_is_asked_or_inside_its_due_window_goes_red(day: int) -> None:
    content = shipped().content
    i = next(i for i, v in enumerate(content.visits) if v.id == KNOT)
    assert any(d.day == day for d in content.days.played), "control: the planted day is a played day"
    assert _knot_problems(_with_knot_on(content, day)) == [Problem(f"visits[{i}]", "knot_in_keeping_window")]


def test_a_knot_the_day_after_the_window_closes_is_clear() -> None:
    content = shipped().content
    assert any(d.day == 33 for d in content.days.played), "control: the first played day past the window"
    assert _knot_problems(_with_knot_on(content, 33)) == []
