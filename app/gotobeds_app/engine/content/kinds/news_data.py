"""Parsers for the news a visit, a villager or an ending's end card says: ordered candidates, each a line and a `when`."""

from typing import Any

from ...fields import Fault, at, choice, listed, obj, text
from .when_data import when_from_data
from ..model import FIRST, NEWS_TAGS, News


def news_candidates(data: Any, where: str, last_holds: bool = True) -> tuple[News, ...]:
    """A visit's news or an end card, in order; an end card's last (`last_holds`) has no `when`, so one always holds."""
    out: list[News] = []
    for i, value in enumerate(listed(data, where, 1)):
        w = f"{where}[{i}]"
        n = obj(value, w, ("line",), ("when", "tag"))
        out.append(News(text(n["line"], at(w, "line")), when_from_data(n["when"], at(w, "when")) if "when" in n else None,
                        choice(n["tag"], at(w, "tag"), (FIRST,)) if "tag" in n else None))
    if last_holds and out[-1].when is not None:
        raise Fault(at(f"{where}[{len(out) - 1}]", "when"), "bad_value")
    return tuple(out)


def speaker_news(data: Any, where: str) -> tuple[News, ...]:
    """A villager's news candidates, in order: each carries a `when`, since a visit's own list supplies the one with none, and a `tag`."""
    out: list[News] = []
    for i, value in enumerate(listed(data, where, 1)):
        w = f"{where}[{i}]"
        n = obj(value, w, ("line", "when", "tag"))
        out.append(News(text(n["line"], at(w, "line")), when_from_data(n["when"], at(w, "when")), choice(n["tag"], at(w, "tag"), NEWS_TAGS)))
    return tuple(out)
