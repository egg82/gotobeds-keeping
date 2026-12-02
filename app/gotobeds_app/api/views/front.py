"""The front room's free time as the play routes show it: sitting an hour, and the arranging shelves (docs/decisions.md,
"Waiting is a vignette, and the odd one is off" and "A shelf is put in order in page state; its clue is the server's")."""

from pydantic import BaseModel

from ... import engine
from ..line_views import LineView, line_view
from .end_slot import EndSlotPreviewView, preview_of


class IdleView(BaseModel):
    """The `wait` offered to sit in the front room, with what it does to the slot before it is sent."""

    hours: int
    ends_slot: bool
    """The hours are the slot's last: sitting them ends the slot, as `end_slot` does."""
    ends: EndSlotPreviewView | None
    """What ending the slot lets go and where it lands, the `end_slot` preview taken after the hour is spent; None unless
    `ends_slot`."""


class JarView(BaseModel):
    id: str
    label: str
    """The name on its label, in Ebba's hand."""
    icon: str
    """The jar's sprite in the cut set's `icons` kind."""
    mark: int
    """The place it belongs at, counted from 0 on the left; Ebba's pencil line across the labels runs unbroken only when
    every jar stands at its mark."""


class ShelfView(BaseModel):
    id: str
    name: str
    jars: list[JarView]
    """The jars as the shelf is found, left to right. Moving them is the page's own business: no command is sent."""
    clue: list[LineView]
    """What the page shows once every jar stands at its mark; empty when the shelf holds nothing."""
    found: bool
    """The player has seen the clue, which the page tells the server with `find_clue`: it sends that when it shows the clue
    and this is false. Always false on a shelf with no clue."""


def idle_view(state: engine.State, world: engine.World) -> IdleView | None:
    sit = engine.idles(state, world)
    if sit is None:
        return None
    ends = engine.sit_end(state, world, sit.hours)
    return IdleView(hours=sit.hours, ends_slot=sit.ends_slot, ends=None if ends is None else preview_of(ends, state, world))


def shelves_view(state: engine.State, content: engine.Content) -> list[ShelfView]:
    """Every shelf to put in order; none once an ending is fixed, when its clue could no longer be recorded."""
    if engine.frozen(state):
        return []
    return [ShelfView(id=s.id, name=s.name,
                      jars=[JarView(id=s.jars[k].id, label=s.jars[k].label, icon=s.jars[k].icon, mark=k) for k in s.start],
                      clue=[line_view(content, x, state) for x in s.clue], found=engine.clue_seen(state, s.id))
            for s in content.shelves]
