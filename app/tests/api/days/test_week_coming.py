"""The line under the strip that sees Martinmas coming (`api/views/days/week.py`, `coming_line`; docs/decisions/endings.md,
"The patron who trusts you most picks the ending"): the last day any work can be done is the day before the ending day,
and from `endings.coming.days` before it through that day the line says so; never once an ending is fixed or the walk
is certain."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.line_views import line_view
from gotobeds_app.api.views.days import week as week_views
from gotobeds_app.api.views.days.week import coming_line
from gotobeds_app.engine.endings.reached import Reached
from gotobeds_app.services import shipped

WORLD = shipped().world()
START = engine.new_game(1, WORLD)


def _coming() -> tuple[int, str]:
    endings = WORLD.content.endings
    assert endings is not None and endings.coming is not None
    return endings.day - 1, endings.coming.line


LAST, LINE = _coming()


def said(state: engine.State) -> str:
    return "".join(s.text for s in line_view(WORLD.content, LINE, state).spans)


def test_the_last_day_is_martinmas_and_the_line_shows_four_weeks_ahead() -> None:
    assert LAST == 283
    assert engine.day_facts(START, WORLD, LAST).feast is not None
    assert coming_line(replace(START, day=254), WORLD) is None
    for day in (255, 270, 282, LAST):
        assert coming_line(replace(START, day=day), WORLD) == said(START), day
    assert coming_line(replace(START, day=LAST + 1), WORLD) is None


def test_no_line_once_an_ending_is_fixed() -> None:
    fixed = replace(START, day=270, ending=Reached("spread_thin", "spread", "memories"))
    assert coming_line(fixed, WORLD) is None


def test_no_line_once_the_walk_is_certain(monkeypatch: pytest.MonkeyPatch) -> None:
    def walk_soon(s: engine.State, w: engine.World) -> int:
        return s.day + 3

    monkeypatch.setattr(week_views.engine, "walk_day", walk_soon)
    assert coming_line(replace(START, day=270), WORLD) is None


def test_the_strip_marks_the_last_day_once_it_is_in_view() -> None:
    week = week_views.week_view(replace(START, day=LAST - 3), WORLD)
    assert [d.day.day for d in week if d.last_day] == [LAST]
    marked = next(d for d in week if d.last_day)
    assert marked.day.feast is not None
    assert not any(d.last_day for d in week_views.week_view(replace(START, day=LAST - 7), WORLD))
    assert not any(d.last_day for d in week_views.week_view(replace(START, day=LAST + 1), WORLD))
