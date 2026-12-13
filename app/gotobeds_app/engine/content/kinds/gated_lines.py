"""A visit's opening or request: line ids, each plain or `{"line", "when"?}`, the `when` as a scene's (`kinds/when_data.py`)."""

from typing import Any

from ...fields import Fault, at, listed, obj, text
from ..model import When
from .when_data import when_from_data


def gated_lines_from_data(data: Any, where: str, min_len: int, gated_from: int = 0) -> tuple[tuple[str, ...], tuple[When | None, ...]]:
    """The line ids of an opening or request and, for each, the `when` it carries (None: always said), or () when none
    carries one. An entry before `gated_from` carrying a `when` is `bad_value`: a request's first two lines are the ask
    and the signs a return says in other words (`counter/news.py`), so they are always said."""
    ids: list[str] = []
    whens: list[When | None] = []
    for i, entry in enumerate(listed(data, where, min_len)):
        w = f"{where}[{i}]"
        if isinstance(entry, str):
            ids.append(text(entry, w))
            whens.append(None)
            continue
        o = obj(entry, w, ("line",), ("when",))
        if "when" in o and i < gated_from:
            raise Fault(at(w, "when"), "bad_value")
        ids.append(text(o["line"], at(w, "line")))
        whens.append(when_from_data(o["when"], at(w, "when")) if "when" in o else None)
    return tuple(ids), (tuple(whens) if any(w is not None for w in whens) else ())
