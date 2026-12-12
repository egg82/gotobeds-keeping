"""The load-time checks on Bryony's picking (`engine/content/kinds/picking.py`) and on a sourcing's `windows`: the picking
names a calendar event and lines that exist, a window names one of its sourcing's `brings`, and only an event sourcing
has windows (a forager's or the herb bed's comes whatever the date). That a route brings each needed input in time is the
guarantee's (`supply_checks.py`)."""

from collections.abc import Iterator

from ..engine import Calendar, Content
from .problem import Problem

LINES = ("prompt", "prompt_wary", "walked", "walked_wary")


def picking_lines(content: Content) -> list[tuple[str, tuple[str, ...], set[str]]]:
    """The picking's lines as `checks.py` counts who says what: all in the shop's voice."""
    picking = content.picking
    return [] if picking is None else [(f"picking.{k}", (getattr(picking, k),), set[str]()) for k in LINES]


def check_picking(content: Content, calendar: Calendar) -> Iterator[Problem]:
    for i, s in enumerate(content.sourcing):
        brought = {x for x, _ in s.brings}
        for x, _, _ in s.windows:
            if s.supply.kind != "event":
                yield Problem(f"sourcing[{i}].windows", "not_event")
                break
            if x not in brought:
                yield Problem(f"sourcing[{i}].windows.{x}", "not_brought")
    picking = content.picking
    if picking is None:
        return
    if picking.event not in {e.id for e in calendar.events}:
        yield Problem("picking.event", "unknown_id")
    lines = {x.id for x in content.lines}
    yield from (Problem(f"picking.{k}", "unknown_id") for k in LINES if getattr(picking, k) not in lines)
