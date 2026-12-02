"""A line of speech as every route shows it. Names and text are display words only: the page keys on ids and fields."""

from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel

from .. import engine


class PieceView(BaseModel):
    """A diagnosis piece a phrase points at."""

    kind: str
    """"feature", "condition" or "remedy"."""
    id: str
    """The id of the feature, condition or remedy of the visit's case."""


class SpanView(BaseModel):
    """A run of a line's text."""

    text: str
    points_at: list[PieceView]
    """What the page links this text to; empty for plain text."""
    cue: str | None
    """A portrait beat shown as this span is read (for example "yawn"), or None."""


class SpeakerView(BaseModel):
    """Who says a line: a villager, or the shop's own voice."""

    kind: Literal["villager", "shop"]
    id: str | None
    """The villager's id; None for the shop."""
    name: str | None
    """The villager's display name; None for the shop."""


class LineView(BaseModel):
    """One line to show."""

    id: str
    speaker: SpeakerView
    mood: str
    """The speaker's mood for the line, an authored word the page may pick a portrait by."""
    spans: list[SpanView]
    """The text in order; a plain line is one span pointing at nothing."""
    backdrop: str | None = None
    """The picture to draw behind the line, "counter" or "window"; None when the page keeps the one it has."""


def speaker_view(content: engine.Content, speaker: str) -> SpeakerView:
    if speaker == "shop":
        return SpeakerView(kind="shop", id=None, name=None)
    villager = next(v for v in content.villagers if v.id == speaker)
    return SpeakerView(kind="villager", id=villager.id, name=villager.name)


def line_view(content: engine.Content, line_id: str, state: engine.State, fills: Mapping[str, str] | None = None) -> LineView:
    """The line with this id, as it reads for the player of `state`, each span with a `fills` field said as `fills` gives
    it (as authored where `fills` has none); the content checks guarantee every id a beat names exists."""
    line = next(ln for ln in content.lines if ln.id == line_id)
    given = fills or {}
    spans = [SpanView(text=given.get(s.fills, s.text) if s.fills else engine.said(state, s), cue=s.cue,
                      points_at=[PieceView(kind=p.kind, id=p.id) for p in s.points_at])
             for s in line.spans]
    return LineView(id=line.id, speaker=speaker_view(content, line.speaker), mood=line.mood, spans=spans, backdrop=line.backdrop)


def passing_lines(content: engine.Content, lines: tuple[str, ...], state: engine.State) -> list[LineView]:
    """The lines a preview lists for what goes unseen as days pass."""
    return [line_view(content, line, state) for line in lines]
