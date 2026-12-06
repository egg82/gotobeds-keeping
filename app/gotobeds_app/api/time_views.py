"""The time previews as the play routes show them: what a wait could aim at, and the days a command passes. Built from the
engine's `waitable` and previews (`views/end_slot.py` is what ending a slot lets go); the page draws them and knows no rule of its own."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .day_views import DayView, day_shown
from .line_views import LineView, line_view
from .views.end_slot import EndSlotPreviewView, end_slot_view

__all__ = ["EndSlotPreviewView", "WaitableView", "WaitablesView", "end_slot_view", "passing", "waitables_view"]


class WaitableView(BaseModel):
    """A feast or event a `wait_for` could name."""

    id: str
    name: str
    kind: Literal["feast", "event"]
    arrives: DayView | None
    """The day `wait_for` this id would land on; None when the rules refuse it, and `refused` says why. The days it
    passes are `wait-preview`'s, asked for the one row opened."""
    refused: str | None
    """The refusal code (`no_such_day`, `past_the_walk`, `played_day_between`, `lands_empty`); None when `arrives` is there."""


class WaitablesView(BaseModel):
    items: list[WaitableView]
    """Every feast, then every event, in the calendar's order."""


def passing(before: engine.State, command: engine.Command, world: engine.World) -> tuple[list[DayView], list[LineView]]:
    """The days a command passes and the shop's line on them, from the preview it takes its result from: a `wait_for`'s
    days, or the days an `end_slot` skips and an arc's line; nothing for any other command or an end of slot with no skip."""
    if isinstance(command, engine.WaitFor):
        return [day_shown(before, world, d) for d in engine.preview_wait(before, world, command.target).days], []
    if isinstance(command, engine.EndSlot):
        preview = engine.preview_end_slot(before, world)
    else:
        preview = None
    if preview is None:
        return [], []
    line = [] if preview.skip_line is None else [line_view(world.content, preview.skip_line, before)]
    return [day_shown(before, world, d) for d in preview.skipped], line


def waitables_view(state: engine.State, world: engine.World) -> WaitablesView:
    return WaitablesView(items=[WaitableView(id=w.id, name=w.name, kind=w.kind, refused=w.refused,
                                             arrives=None if w.preview is None else day_shown(state, world, w.preview.arrives))
                                for w in engine.waitable(state, world)])
