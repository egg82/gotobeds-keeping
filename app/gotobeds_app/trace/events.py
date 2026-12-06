"""What the page may report about a playthrough (`POST /api/page-events`): a fixed allow-list of event kinds, each with
its own fields, every one an id, a count or a duration (docs/decisions/account.md, "A playthrough is traced by ids").

A field the schema does not name is dropped unread, and a body naming an unknown kind, or a field outside its limits,
is refused whole. Each accepted event is one `page.event` log line, which the trace reader selects on."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

EVENT = "page.event"
"""The log event every accepted report is written as."""

MAX_BODY = 2048
"""Bytes a report may take; a larger body is refused before it is parsed."""

Id = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:\-]{1,64}$")]
"""A content id, a screen or a control's key: no spaces, so no sentence fits."""
Seconds = Annotated[float, Field(ge=0, le=10_000_000)]


class _Event(BaseModel):
    save: int | None = Field(default=None, ge=1, le=2**31 - 1)
    """The save the page had open; None before one is opened (the title screen)."""
    since: Seconds | None = None
    """Seconds since this save's previous event in this page load; None for its first."""


class MinigameOpenEvent(_Event):
    kind: Literal["minigame_open"]
    minigame: Id
    case: Id


class MinigameCloseEvent(_Event):
    kind: Literal["minigame_close"]
    minigame: Id
    case: Id
    seconds: Seconds
    """How long it was open."""


class StepAddEvent(_Event):
    kind: Literal["step_add"]
    piece: Id
    """The key of the control that pencilled the step."""


class StepUndoEvent(_Event):
    kind: Literal["step_undo"]
    piece: Id


class RefusedEvent(_Event):
    kind: Literal["refused"]
    target: Id
    """What was tapped and shook."""


class RulesOpenEvent(_Event):
    kind: Literal["rules_open"]
    minigame: Id


class PanelOpenEvent(_Event):
    kind: Literal["panel_open"]
    panel: Id
    """A screen, a sheet, or a section of one (the grimoire's notes)."""


class DwellEvent(_Event):
    kind: Literal["dwell"]
    line: Id
    seconds: Seconds
    """How long the line was on screen before the next took its place."""


class LeaveEvent(_Event):
    kind: Literal["leave"]
    screen: Id
    """The topmost screen as the page was hidden or closed."""
    minigame: Id | None = None
    case: Id | None = None


class LongTaskEvent(_Event):
    kind: Literal["long_task"]
    screen: Id
    """The topmost screen when the page's main thread stalled."""
    seconds: Seconds
    """How long it was blocked."""


class ErrorEvent(_Event):
    kind: Literal["error"]
    name: Annotated[str, StringConstraints(pattern=r"^[A-Za-z_$][\w$]{0,39}$")]
    """The error's class name (`TypeError`), or `rejected` for a rejection that is not an Error; never its message."""
    source: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:/\-]{0,120}$")]
    """The file and line of the top frame."""


PageEvent = Annotated[MinigameOpenEvent | MinigameCloseEvent | StepAddEvent | StepUndoEvent | RefusedEvent | RulesOpenEvent
                      | PanelOpenEvent | DwellEvent | LeaveEvent | LongTaskEvent | ErrorEvent, Field(discriminator="kind")]


def fields_of(event: _Event) -> dict[str, object]:
    """The event's fields as its log line carries them, kind first."""
    dumped = event.model_dump()
    return {"kind": dumped.pop("kind"), **dumped}
