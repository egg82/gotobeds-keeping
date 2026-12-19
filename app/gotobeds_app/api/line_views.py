"""A line of speech as every route shows it. Names and text are display words only: the page keys on ids and fields."""

import os
from collections.abc import Mapping
from typing import Literal, get_args

from pydantic import BaseModel

from .. import engine

BackdropName = Literal["counter", "window", "front", "step"]
LightName = Literal["dawn", "four_am", "dusk", "lamp"]
_BACKDROPS: dict[str, BackdropName] = {n: n for n in get_args(BackdropName)}
_LIGHTS: dict[str, LightName] = {n: n for n in get_args(LightName)}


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
    backdrop: BackdropName | None = None
    """The picture to draw behind the line: the counter, the causeway through the window, the shop's front with its door
    open, or the causeway from the back door with its step; None when the page keeps the one it has."""
    figures: list[int] = []
    """The posts a still figure stands at in the picture, one entry per figure; 0 is the back step."""
    light: LightName | None = None
    """The light the picture is drawn in; None for the slot's own hour."""
    hand: Literal["ebba"] | None = None
    """Whose hand the line is written in: `"ebba"`, her notes' slanted face and violet ink, drawn with no portrait; None
    for the speaker's own way."""
    act: str | None = None
    """The words of the button on the card before this one, in place of "Go on": this line is an ending's big act. The
    button sends what "Go on" sends; None for any other line."""
    winter: Literal[True] | None = None
    """True for the composed line and the lines of a winter passage (`views/days/passage.py`): the page counts a pager's
    dots over these lines alone, so what plays after the passage is a pager of its own; None for any other line."""


class UnfilledSpan(Exception):
    """A line with a filled span was built with nothing to fill it: its authored placeholder would reach the player."""


def strict_fills() -> bool:
    """Whether an unfilled span raises (the tests set `GOTOBEDS_STRICT_FILLS`); a live server says the
    authored text instead of failing the page."""
    return os.environ.get("GOTOBEDS_STRICT_FILLS") == "1"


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
    if strict_fills():
        for s in line.spans:
            if s.fills and s.fills not in given:
                raise UnfilledSpan(f"line {line_id} has a span filled with {s.fills!r} and its view gave none")
    spans = [SpanView(text=given.get(s.fills, s.text) if s.fills else engine.said(state, s), cue=s.cue,
                      points_at=[PieceView(kind=p.kind, id=p.id) for p in s.points_at])
             for s in line.spans]
    return LineView(id=line.id, speaker=speaker_view(content, line.speaker), mood=line.mood, spans=spans,
                    backdrop=_BACKDROPS.get(line.backdrop or ""), figures=list(line.figures),
                    light=_LIGHTS.get(line.light or ""), hand="ebba" if line.hand == "ebba" else None, act=line.act)


def passing_lines(content: engine.Content, lines: tuple[str, ...], state: engine.State) -> list[LineView]:
    """The lines a preview lists for what goes unseen as days pass."""
    return [line_view(content, line, state) for line in lines]
