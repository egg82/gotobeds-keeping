"""Ebba's list headed "if nobody minded" as the grimoire shows it (docs/decisions/marsh.md, "A name on Ebba's list is
written once, and the water mark moves"): a blank line per patron and the shopkeeper's last, each name in the order it
was written. The server decides every name (`engine.list_names`); the page only lays it out."""

from pydantic import BaseModel

from ... import engine
from ..day_views import DayView, day_view


class ListLineView(BaseModel):
    name: str | None
    """The name as the shopkeeper wrote it; None for a blank line, which never says whose it will be."""
    written: DayView | None
    """The day it was written; None while blank."""
    yours: bool
    """The last line, the shopkeeper's own: only the hardest ending writes it, in the save's own name."""


class BlankListView(BaseModel):
    lines: list[ListLineView]
    """Names first, in the order written, then the blank lines, then the shopkeeper's."""
    pinned: bool
    """A name is written, so the sheet is pinned beside her notes from then on; before that it lies among them."""


def blank_list_view(state: engine.State, world: engine.World, notes_shown: bool) -> BlankListView | None:
    """The sheet once Ebba's notes are shown or a name is written; None before."""
    names = engine.list_names(state, world)
    if not names and not notes_shown:
        return None
    text = {e.id: e.text for e in world.content.grimoire.entries}
    lines = [ListLineView(name=text[n.entry], written=day_view(engine.day_facts(state, world, n.day)), yours=False) for n in names]
    blanks = engine.list_lines(world) - 1 - len(lines)
    lines += [ListLineView(name=None, written=None, yours=False) for _ in range(blanks)]
    day = engine.yours_written(state, world)
    yours = ListLineView(name=None, written=None, yours=True) if day is None else \
        ListLineView(name=state.name, written=day_view(engine.day_facts(state, world, day)), yours=True)
    return BlankListView(lines=[*lines, yours], pinned=bool(names))
