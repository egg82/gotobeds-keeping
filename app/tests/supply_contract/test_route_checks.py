"""The load-time checks on Bryony's picking and a sourcing's windows (`content/source_checks.py`), each shown by planting
one bad entry in the shipped content."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.content.source_checks import check_picking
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
