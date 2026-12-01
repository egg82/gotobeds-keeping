"""The checks on a beat's `when` (the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine import Content
from .problem import Problem


def _states(content: Content, beat: str) -> set[str]:
    """Every state `beat` can stand in (`engine/passing/beat_state.py`)."""
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        return {"unmet", "seen"}
    if visit.kind == "trade":
        return {"unmet", "traded", "left"}
    owes = any(r.hands_over is not None or r.works is not None for r in visit.on_outcome.values())
    return {"unmet", "open", "none", *visit.on_outcome, *(["owed"] if owes else []),
            *(["left"] if visit.due_in_days is None else [])}


def check_whens(content: Content) -> Iterator[Problem]:
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    for i, s in enumerate(content.scenes):
        if s.when is None or s.when.beat not in beats:
            continue
        can = _states(content, s.when.beat)
        yield from (Problem(f"scenes[{i}].when.is[{j}]", "unknown_state") for j, x in enumerate(s.when.states) if x not in can)
