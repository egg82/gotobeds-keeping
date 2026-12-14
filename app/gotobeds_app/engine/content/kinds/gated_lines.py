"""A visit's opening or request: line ids, each plain or `{"line", "when"?, "variants"?}`, the `when` as a scene's
(`kinds/when_data.py`). `variants`, `[{"line", "when"}]` in order, are lines said in the base line's place: they are
flattened in just before it, and each member of the group is said only while its own `when` holds and no earlier
member's does, the base last (`counter/news.py`)."""

from typing import Any

from ...fields import Fault, at, listed, obj, text
from ..model import When
from .when_data import when_from_data

Gated = tuple[tuple[str, ...], tuple[When | None, ...], tuple[tuple[int, ...], ...]]


def gated_lines_from_data(data: Any, where: str, min_len: int, gated_from: int = 0) -> Gated:
    """The line ids of an opening or request, the `when` each carries (None: always said) or () when none carries one,
    and the positions of the earlier members of each line's variant group or () when no line has variants. An entry
    before `gated_from` carrying a `when` or variants is `bad_value`: a request's first two lines are the ask and the
    signs a return says in other words (`counter/news.py`), so they are always said."""
    ids: list[str] = []
    whens: list[When | None] = []
    before: list[tuple[int, ...]] = []
    for i, entry in enumerate(listed(data, where, min_len)):
        w = f"{where}[{i}]"
        if isinstance(entry, str):
            ids.append(text(entry, w))
            whens.append(None)
            before.append(())
            continue
        o = obj(entry, w, ("line",), ("when", "variants"))
        for key in ("when", "variants"):
            if key in o and i < gated_from:
                raise Fault(at(w, key), "bad_value")
        group: list[int] = []
        for k, variant in enumerate(listed(o["variants"], at(w, "variants"), 1) if "variants" in o else []):
            vw = f"{at(w, 'variants')}[{k}]"
            v = obj(variant, vw, ("line", "when"))
            before.append(tuple(group))
            group.append(len(ids))
            ids.append(text(v["line"], at(vw, "line")))
            whens.append(when_from_data(v["when"], at(vw, "when")))
        before.append(tuple(group))
        ids.append(text(o["line"], at(w, "line")))
        whens.append(when_from_data(o["when"], at(w, "when")) if "when" in o else None)
    return (tuple(ids), tuple(whens) if any(x is not None for x in whens) else (),
            tuple(before) if any(before) else ())
