"""The wants on the ledger as the play routes show them (`engine/counter/wants.py`; docs/decisions.md, "A slot with
nothing more in it closes on a vignette"): each with its line in the shop's voice and the arrival it waits on."""

from pydantic import BaseModel

from ... import engine
from ...engine.counter.wants import standing
from ..day_views import DayView, day_view
from ..line_views import LineView, line_view


class WantView(BaseModel):
    """Something the shop wants that a calendar event will bring. Shown, never owed: it holds no slot, never lapses and
    moves no trust. `decline` naming `scene` turns it down; a `make` of `recipe` clears it."""

    scene: str
    """The scene that put it on the ledger: what `decline` names to turn it down."""
    recipe: str
    line: LineView
    """What its note says, in the shop's voice."""
    event: str
    event_name: str
    arrives: DayView | None
    """The day the event comes: today while it holds today, else the next day it begins; None when the calendar has no
    later one."""


def wants_view(state: engine.State, world: engine.World) -> list[WantView]:
    out: list[WantView] = []
    for scene, want in standing(state, world):
        here = any(e.id == want.event for e in world.calendar.facts(state.day).events)
        day = state.day if here else world.calendar.next_start(state.day, want.event)
        out.append(WantView(scene=scene, recipe=want.recipe, line=line_view(world.content, want.line, state), event=want.event,
                            event_name=next(e.name for e in world.calendar.events if e.id == want.event),
                            arrives=None if day is None else day_view(engine.day_facts(state, world, day))))
    return out
