"""Where the player is reading at the counter (`saves/places.py`), as the play routes keep and show it. The server keeps
the place and the page draws it, so leaving to the menu and coming back draws exactly what was drawn: what the last
command said, the line the slip stands at, the days-passed pages if they were still open, an introduction's line."""

import logging

from pydantic import BaseModel, Field

from ... import engine, logs
from ...saves.interface import Place
from ..counter_views import counter_view
from ..views.wall.ledger import ledger_view
from ..day_views import DayView
from ..line_views import LineView
from ..views.items import PersonView
from .screens import Screens

log = logging.getLogger("gotobeds.api")
INDEX_MAX = 999
"""The furthest line a place may name: far past any talk, so a wrong index is bounded and the page's clamp takes it."""


class SaidView(BaseModel):
    """A line a command made someone say, with the people the page may draw while it is read."""

    line: LineView
    people: list[PersonView]
    """Whoever was at the counter when the command was sent; for a villager's line, then whoever waited on the ledger (a
    hand-over answers from the wall). A shop line is drawn with the visitor only, and one said on landing, after a line
    `in_ended_slot`, with nobody: the visitor was left in the slot that ended."""
    in_ended_slot: bool = False
    """Said in the slot the command ended, before the day and the slot moved on: an exit, or a name written as a beat was
    let go. These come first in `said`, and the page reads them in the room as it stood before the command. False for what
    is said on landing (`time_views.passing`), and for every line of a command that ends no slot."""


class PlaceView(Screens):
    """Where the player is reading. With no place kept, or one written before the log or the showing moved on, it is the
    start of the current beat: nothing said, the first line, no pages open, no note, no screen open over the counter."""

    after: int
    """The log length this place belongs to: what a `POST place` names."""
    said: list[SaidView]
    """What the command that began this reading made someone say, as its `CommandResult.said`: the page reads these
    before the beat's own lines. A command that says nothing and leaves the same showing (the same beat, slot and day)
    keeps the reading it found, these included."""
    passed: list[DayView]
    """The days that command passed, as its `CommandResult.passed`."""
    index: int
    """The line the slip stands at, counted through `said`, then the beat's lines, then the slot's closing line."""
    pages: bool
    """The days-passed pages for `passed` are still open."""
    note: str | None
    """An introduction's line on show: an `introduce` for a greyed control the step was not on says it, and it stays
    while the reading is kept."""


class PlaceBody(Screens):
    after: int
    """The log length the page last saw; a place written at another is left as it is."""
    index: int = Field(ge=0, le=INDEX_MAX)
    pages: bool


def showing_of(state: engine.State, world: engine.World) -> str:
    """The showing a place is kept for: the day, the slot and the beat at the counter."""
    return f"{state.day}:{state.slot.value}:{engine.counter(state, world) or ''}"


def start_of(state: engine.State) -> PlaceView:
    return PlaceView(after=state.turn, said=[], passed=[], index=0, pages=False, note=None)


def place_view(save_id: int, place: Place | None, state: engine.State, world: engine.World) -> PlaceView:
    """`place` when it was written at this log length and for this showing; else the start of the current beat, as for
    a stored place that no longer reads as a PlaceView (logged `save.place_unread`)."""
    if place is None or place.position != state.turn or place.showing != showing_of(state, world):
        return start_of(state)
    try:
        return PlaceView.model_validate({**place.fields, "after": state.turn})
    except ValueError:
        logs.warning(log, "save.place_unread", save=save_id, position=place.position)
        return start_of(state)


def note_of(before: engine.State, command: engine.Command, world: engine.World) -> str | None:
    """The line an `introduce` says: a greyed control's step, tapped while the step now was another or none."""
    if not isinstance(command, engine.Introduce):
        return None
    step = engine.introduction_step(before, world)
    if step is not None and step.id == command.intro:
        return None
    return next((g.tapped for g in engine.greyed(before, world) if g.id == command.intro), None)


def said_views(before: engine.State, after: engine.State, said: list[LineView], landed: list[LineView],
               world: engine.World) -> list[SaidView]:
    """`said`, what the command made someone say where it was sent from, then `landed`, what is said of where it lands."""
    if not said and not landed:
        return []
    visit = counter_view(before, world)
    here = [] if visit is None else visit.who
    waiting = [entry.villager for entry in ledger_view(before, world)]
    ended = bool(said) and (after.day, after.slot) != (before.day, before.slot)
    still = [] if ended else here
    return [*(SaidView(line=line, people=here if line.speaker.kind == "shop" else [*here, *waiting], in_ended_slot=ended) for line in said),
            *(SaidView(line=line, people=still if line.speaker.kind == "shop" else [*still, *waiting]) for line in landed)]


def next_place(save_id: int, found: Place | None, before: engine.State, after: engine.State, command: engine.Command,
               said: list[LineView], landed: list[LineView], passed: list[DayView], world: engine.World) -> Place | None:
    """The place a command leaves, written with it; None when it cannot be built or does not read back as a PlaceView,
    logged `save.place_skipped` with the error's class: a place never stops a command, which appends without one."""
    try:
        place = built_place(save_id, found, before, after, command, said, landed, passed, world)
        PlaceView.model_validate({**place.fields, "after": place.position})
    except Exception as ex:
        logs.warning(log, "save.place_skipped", save=save_id, position=after.turn, reason=type(ex).__name__)
        return None
    return place


def built_place(save_id: int, found: Place | None, before: engine.State, after: engine.State, command: engine.Command,
                said: list[LineView], landed: list[LineView], passed: list[DayView], world: engine.World) -> Place:
    """A new reading at the command's first line (what it made someone say, `said`, then what is said of the slot it
    lands on, `landed`), or, for a command that says nothing, passes no day and leaves the same
    showing, the reading it found (its note replaced by the command's own, if any). Either opens no screen: the page,
    which knows what it still shows after the command, writes that."""
    showing = showing_of(after, world)
    note = note_of(before, command, world)
    kept = place_view(save_id, found, before, world)
    if not said and not landed and not passed and showing == showing_of(before, world):
        view = kept.model_copy(update={"note": note if note is not None else kept.note, "screens": []})
    else:
        view = PlaceView(after=after.turn, said=said_views(before, after, said, landed, world), passed=passed, index=0, pages=bool(passed),
                         note=note)
    return Place(position=after.turn, showing=showing, fields=view.model_dump(mode="json", exclude={"after"}))
