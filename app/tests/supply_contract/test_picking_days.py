"""A picking Wednesday on which no route brings anything in its window is an ordinary day (docs/decisions/trade.md,
"Bryony walks the route you pick"): the calendar's picking event holds only on the listed days some route is in season,
worked out from the routes' windows (`engine.picking_days`). Willow bark, the last window, ends 9 Sep, so 16 and 23 Sep
are not picking days."""
from dataclasses import replace
from datetime import date

from gotobeds_app import engine
from gotobeds_app.api.views.days.week import week_view
from gotobeds_app.content import load_calendar
from gotobeds_app.engine import Slot, new_game
from gotobeds_app.engine.counter.idle import closing_line
from gotobeds_app.services import shipped

WORLD = shipped().world()
RAW = load_calendar()


def _day(month: int, dom: int) -> int:
    return (date(2026, month, dom) - RAW.first_day).days + 1


def _picking(calendar: engine.Calendar) -> list[int]:
    return [d for d in range(1, 300) if any(m.id == "picking" for m in calendar.facts(d).events)]


def test_the_listed_wednesdays_with_no_route_in_season_are_not_picking_days_and_a_window_reaching_one_brings_it_back():
    listed, shipped_days = _picking(RAW), _picking(WORLD.calendar)
    assert set(listed) - set(shipped_days) == {_day(9, 16), _day(9, 23)}
    assert set(shipped_days) < set(listed) and _day(9, 9) in shipped_days
    holt = next(s for s in WORLD.content.sourcing if s.id == "route_holt")
    later = replace(holt, windows=(("willow_bark", (4, 15), (9, 16)),))
    planted = replace(WORLD.content, sourcing=tuple(later if s is holt else s for s in WORLD.content.sourcing))
    assert set(listed) - set(_picking(engine.picking_days(RAW, planted))) == {_day(9, 23)}


def _strip(monday: int, wednesday: int) -> tuple[list[str], list[str]]:
    state = replace(new_game(1, WORLD), day=monday, slot=Slot.MORNING, hours_left=4)
    shown = next(v.day for v in week_view(state, WORLD) if v.day.day == wednesday)
    return shown.village_names, [e.id for e in shown.events]


def test_an_emptied_wednesday_shows_no_picking_on_the_strip_and_no_tied_line():
    assert _strip(_day(9, 14), _day(9, 16)) == ([], [])
    assert _strip(_day(9, 7), _day(9, 9)) == (["Picking"], ["picking"])
    monday = replace(new_game(1, WORLD), day=_day(9, 14), slot=Slot.MORNING, hours_left=4)
    tied = replace(monday, day=_day(9, 16), asked=(("ring", "bryony"),))
    assert closing_line(tied, WORLD) != "picking_tied"
    assert closing_line(replace(tied, day=_day(9, 9)), WORLD) == "picking_tied"
