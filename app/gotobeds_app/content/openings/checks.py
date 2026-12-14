"""The `when` on an opening or request line (`engine/counter/news.py`) is checked as a scene's is (`when_checks.gated`), and
here: `unknown_id` at `visits[i].opening[j].when.beat` or `visits[i].request[j].when.beat` (or `when[k].beat`): no visit
or scene has that id."""

from collections.abc import Iterator

from ...engine import Content, When
from ..problem import Problem
from ..variants.paths import line_at


def opening_whens(content: Content) -> list[tuple[str, str, When | None]]:
    """Every opening line's `when` with its `where` path and its visit's id, in content order."""
    return [(f"visits[{i}].{line_at('opening', v.opening_before, j)}", v.id, when) for i, v in enumerate(content.visits)
            for j, when in enumerate(v.opening_when)]


def request_whens(content: Content) -> list[tuple[str, str, When | None]]:
    """Every request line's `when` with its `where` path and its visit's id, in content order."""
    return [(f"visits[{i}].{line_at('request', v.request_before, j)}", v.id, when) for i, v in enumerate(content.visits)
            for j, when in enumerate(v.request_when)]


def check_openings(content: Content) -> Iterator[Problem]:
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    for where, _, when in (*opening_whens(content), *request_whens(content)):
        found = () if when is None else when.conditions
        yield from (Problem(f"{where}.when{'' if len(found) == 1 else f'[{k}]'}.beat", "unknown_id")
                    for k, c in enumerate(found) if c.beat is not None and c.beat not in beats)
