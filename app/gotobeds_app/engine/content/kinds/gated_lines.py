"""A visit's opening: line ids, each plain or `{"line", "when"?}`, the `when` as a scene's (`kinds/when_data.py`)."""

from typing import Any

from ...fields import at, listed, obj, text
from ..model import When
from .when_data import when_from_data


def gated_lines_from_data(data: Any, where: str, min_len: int) -> tuple[tuple[str, ...], tuple[When | None, ...]]:
    """The line ids of an opening and, for each, the `when` it carries (None: always said), or () when none carries one."""
    ids: list[str] = []
    whens: list[When | None] = []
    for i, entry in enumerate(listed(data, where, min_len)):
        w = f"{where}[{i}]"
        if isinstance(entry, str):
            ids.append(text(entry, w))
            whens.append(None)
            continue
        o = obj(entry, w, ("line",), ("when",))
        ids.append(text(o["line"], at(w, "line")))
        whens.append(when_from_data(o["when"], at(w, "when")) if "when" in o else None)
    return tuple(ids), (tuple(whens) if any(w is not None for w in whens) else ())
