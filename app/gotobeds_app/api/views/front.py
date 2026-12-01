"""The front room's free time as the play routes show it: sitting an hour, and the arranging shelves (docs/decisions.md,
"Waiting is a vignette, and the odd one is off" and "A shelf is put in order in page state; its clue is the server's")."""

from pydantic import BaseModel

from ... import engine
from ..line_views import LineView, line_view


class IdleView(BaseModel):
    """The `wait` offered to sit in the front room, with what it does to the slot before it is sent."""

    hours: int
    ends_slot: bool
    """The hours are the slot's last: sitting them leaves it none, so ending it is all that takes time afterwards."""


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


def idle_view(state: engine.State, world: engine.World) -> IdleView | None:
    sit = engine.idles(state, world)
    return None if sit is None else IdleView(hours=sit.hours, ends_slot=sit.ends_slot)


def shelves_view(state: engine.State, content: engine.Content) -> list[ShelfView]:
    return [ShelfView(id=s.id, name=s.name,
                      jars=[JarView(id=s.jars[k].id, label=s.jars[k].label, icon=s.jars[k].icon, mark=k) for k in s.start],
                      clue=[line_view(content, x, state) for x in s.clue])
            for s in content.shelves]
