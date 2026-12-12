"""The load-time checks on Bryony's picking and a sourcing's windows (`content/source_checks.py`), each shown by planting
one bad entry in the shipped content."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.content.source_checks import check_picking
from gotobeds_app.engine import CERTAIN_DAYS, Slot
from gotobeds_app.engine.content import Content
from gotobeds_app.services import shipped

LIB = shipped()
ROUTE = next(i for i, s in enumerate(LIB.content.sourcing) if s.windows)
FORAGE = next(i for i, s in enumerate(LIB.content.sourcing) if s.supply.kind == "forage")


def _with(content: Content, i: int, **fields: object) -> Content:
    return replace(content, sourcing=tuple(replace(s, **fields) if k == i else s for k, s in enumerate(content.sourcing)))


def _found(content: Content) -> set[tuple[str, str]]:
    return {(p.where, p.reason) for p in check_picking(content, LIB.calendar)}


def test_the_shipped_picking_and_windows_pass_and_the_control_has_something_to_check() -> None:
    assert LIB.content.picking is not None and LIB.content.sourcing[ROUTE].windows
    assert _found(LIB.content) == set()
    assert not [p for p in check_content(LIB.content, LIB.calendar, LIB.cases) if "picking" in p.where or "windows" in p.where]


def test_a_window_on_a_sourcing_that_is_not_an_event_is_refused() -> None:
    planted = _with(LIB.content, FORAGE, windows=(("sundew", (6, 1), (8, 31)),))
    assert (f"sourcing[{FORAGE}].windows", "not_event") in _found(planted)


def test_a_window_for_an_ingredient_the_route_does_not_bring_is_refused() -> None:
    planted = _with(LIB.content, ROUTE, windows=(("no_such_plant", (6, 1), (8, 31)),))
    assert (f"sourcing[{ROUTE}].windows.no_such_plant", "not_brought") in _found(planted)


def test_a_picking_event_the_calendar_lacks_is_refused() -> None:
    assert LIB.content.picking is not None
    planted = replace(LIB.content, picking=replace(LIB.content.picking, event="no_such_event"))
    assert ("picking.event", "unknown_id") in _found(planted)


def test_a_picking_line_that_does_not_exist_is_refused() -> None:
    assert LIB.content.picking is not None
    planted = replace(LIB.content, picking=replace(LIB.content.picking, walked_wary="no_such_line"))
    assert ("picking.walked_wary", "unknown_id") in _found(planted)


def test_a_picking_line_spoken_by_a_villager_is_refused_as_the_shops_to_say() -> None:
    assert LIB.content.picking is not None
    villager = next(x.id for x in LIB.content.lines if x.speaker != "shop")
    planted = replace(LIB.content, picking=replace(LIB.content.picking, prompt=villager))
    assert (f"picking.prompt:{villager}", "wrong_speaker") in {(p.where, p.reason) for p in check_content(planted, LIB.calendar, LIB.cases)}


def _beat_on(content: Content, beat: str, day: int) -> Content:
    """`content` with `beat` placed on `day`'s morning in place of where it stands."""
    played = tuple(replace(d, beats={**d.beats, Slot.MORNING: tuple(b for b in d.beats[Slot.MORNING] if b != beat)}) for d in content.days.played)
    moved = tuple(replace(d, beats={**d.beats, Slot.MORNING: (*d.beats[Slot.MORNING], beat)}) if d.day == day else d for d in played)
    return replace(content, days=replace(content.days, played=moved))


def test_a_picking_day_inside_the_days_a_tie_is_shown_is_refused_and_one_after_them_is_not() -> None:
    assert LIB.content.picking is not None
    first = next(d for d in range(1, 300) if LIB.calendar.within(d, LIB.content.picking.event, 0, 0))
    tying = next(v.id for v in LIB.content.visits if any(r.asker == "bryony" for r in v.on_outcome.values()))
    for day, refused in ((first - 1, True), (first, True), (first - CERTAIN_DAYS - 3, False)):
        assert (("picking.closed", "walk_shown") in _found(_beat_on(LIB.content, tying, day))) is refused, day
