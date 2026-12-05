"""The front room's arranging shelves as the play routes show them (docs/decisions/counter.md, "A shelf is put in order
in page state; its clue is the server's")."""

from pydantic import BaseModel

from ... import engine
from ..line_views import LineView, line_view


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


def shelves_view(state: engine.State, content: engine.Content) -> list[ShelfView]:
    """Every shelf to put in order; none once an ending is fixed, when its clue could no longer be recorded."""
    if engine.frozen(state):
        return []
    return [ShelfView(id=s.id, name=s.name,
                      jars=[JarView(id=s.jars[k].id, label=s.jars[k].label, icon=s.jars[k].icon, mark=k) for k in s.start],
                      clue=[line_view(content, x, state) for x in s.clue], found=engine.clue_seen(state, s.id))
            for s in content.shelves]
