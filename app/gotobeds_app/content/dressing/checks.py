"""The checks on the room's dressing (`engine/content/kinds/dressing.py`) that reach across kinds: every `when` it carries
is checked as a scene's is (`when_checks.gated`), and here:

- `unknown_id` at `dressing.places[i].options[j].when.beat` (or `when[k].beat`): no visit or scene has that id."""

from collections.abc import Iterator

from ...engine import Content, When
from ..problem import Problem


def dressing_whens(content: Content) -> list[tuple[str, str, When | None]]:
    """Every option's `when` with its `where` path and its place's id, in content order."""
    if content.dressing is None:
        return []
    return [(f"dressing.places[{i}].options[{j}]", p.id, o.when) for i, p in enumerate(content.dressing.places)
            for j, o in enumerate(p.options)]


def check_dressing(content: Content) -> Iterator[Problem]:
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    for where, _, when in dressing_whens(content):
        found = () if when is None else when.conditions
        yield from (Problem(f"{where}.when{'' if len(found) == 1 else f'[{k}]'}.beat", "unknown_id")
                    for k, c in enumerate(found) if c.beat is not None and c.beat not in beats)
