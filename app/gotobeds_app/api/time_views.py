"""The time previews as the play routes show them: what a wait could aim at, and the days a command passes. Built from the
engine's `waitable` and previews (`views/end_slot.py` is what ending a slot lets go); the page draws them and knows no rule of its own."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .day_views import DayView, day_shown, event_name
from .line_views import LineView, line_view
from .views.days.passage import passage_lines
from .views.days.passed import chalk_landed, days_passed_line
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
    slot: Literal["morning", "afternoon", "night"] | None
    """The slot it lands on, on `arrives` (`WaitPreviewView.slot`); None with `arrives`."""
    refused: str | None
    """The refusal code (`no_such_day`, `past_the_walk`, `played_day_between`, `owed_between`, `lands_empty`, `no_sourcing_on_arrival`); None when `arrives` is there."""


class WaitablesView(BaseModel):
    items: list[WaitableView]
    """Every feast, then every event, in the calendar's order."""


def passing(before: engine.State, after: engine.State, command: engine.Command,
            world: engine.World) -> tuple[list[DayView], list[LineView]]:
    """The days a command passes and the shop's one line on them, from the preview it takes its result from: a
    `wait_for`'s days, or the days an `end_slot` skips; the line is an arc's own after its last day, else the one
    composed from what passed (`views/days/passed.py`, read off `after`), then a winter passage's lines on the pass from
    the ending day (`views/days/passage.py`), then, when play lands on a Saturday, its chalk (`chalk_landed`). Nothing for
    any other command."""
    if isinstance(command, engine.WaitFor):
        wait = engine.preview_wait(before, world, command.target)
        days, own, later = list(wait.days), None, wait.arrives.day - before.day
    elif isinstance(command, engine.EndSlot):
        preview = engine.preview_end_slot(before, world)
        days, own, later = list(preview.skipped), preview.skip_line, preview.arrives.day - before.day
    else:
        return [], []
    line = days_passed_line(after, world, days, later) if own is None else line_view(world.content, own, before)
    said = ([] if line is None else [line]) + (passage_lines(after, world, days) if own is None else [])
    landed = chalk_landed(after, world) if after.day > before.day else None
    said += [] if landed is None else [landed]
    return [day_shown(before, world, d) for d in days], said


def waitables_view(state: engine.State, world: engine.World) -> WaitablesView:
    return WaitablesView(items=[WaitableView(id=w.id, name=event_name(state, world, w.id, w.name), kind=w.kind, refused=w.refused,
                                             arrives=None if w.preview is None else day_shown(state, world, w.preview.arrives),
                                             slot=None if w.preview is None else w.preview.slot.value)
                                for w in engine.waitable(state, world)])
