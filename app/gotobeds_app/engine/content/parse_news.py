"""Parsers for the news a visit, a villager or an ending's end card says: ordered candidates, each a line and a `when`."""

from typing import Any

from ..fields import Fault, at, choice, listed, obj, text
from .kinds.when_data import when_from_data
from .model import NEWS_TAGS, News


def news_candidates(data: Any, where: str) -> tuple[News, ...]:
    """A visit's news candidates or an ending's end card, in order; the last has no `when`, so one always holds."""
    out: list[News] = []
    for i, value in enumerate(listed(data, where, 1)):
        w = f"{where}[{i}]"
        n = obj(value, w, ("line",), ("when",))
        out.append(News(text(n["line"], at(w, "line")), when_from_data(n["when"], at(w, "when")) if "when" in n else None))
    if out[-1].when is not None:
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
