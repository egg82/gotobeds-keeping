"""A day that holds a story event names it before it passes (docs/decisions/days.md, "Every played day is worth playing"):
the strip's cell carries the event's name and the skip line says the day goes by with it, once the beat the event is
keyed on has been shown. Both read `days_passed.story_events`, never the feast's name; the line does not say how the
day went, which only the story tells later."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.days.week import week_view
from tests.api.days.test_days_passed import LADY_DAY, PASSED, START, WORLD, frag, said

WEDDING = PASSED.story_events[0]
TOLD = replace(START, results=((WEDDING.beat, "bryony_told"),))
"""Bryony has told you of the wedding at the counter."""


def cell(state: engine.State, day: int = LADY_DAY) -> str | None:
    return next(d.event for d in week_view(replace(state, day=day - 3), WORLD) if d.day.day == day)


def test_the_wedding_is_keyed_on_a_beat_and_a_day() -> None:
    assert (WEDDING.beat, WEDDING.day, WEDDING.name) == ("bryony_tom_cough", LADY_DAY, "Bryony's wedding")
    assert engine.day_facts(START, WORLD, WEDDING.day).feast is not None


def test_the_strip_names_the_event_once_its_beat_is_shown() -> None:
    assert cell(TOLD) == WEDDING.name
    assert cell(START) is None, "the control: before Bryony has told you, the day is only Lady Day"


def test_no_other_day_names_it() -> None:
    week = week_view(replace(TOLD, day=LADY_DAY - 3), WORLD)
    assert [d.day.day for d in week if d.event is not None] == [LADY_DAY]


def test_the_skip_line_names_the_event_as_the_day_passes() -> None:
    days = range(LADY_DAY, LADY_DAY + 1)
    assert frag(WEDDING.line, feast="Lady Day") in said(days, TOLD)
    assert "Bryony" in said(days, TOLD) and "Bryony" not in said(days, START)
