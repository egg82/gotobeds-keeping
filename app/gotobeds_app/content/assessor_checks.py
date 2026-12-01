"""The Assessor's load-time checks (the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine import Calendar, Content
from .problem import Problem


def check_assessor(content: Content, calendar: Calendar) -> tuple[Problem, ...]:
    return tuple(_assessor(content, calendar))


def _assessor(content: Content, calendar: Calendar) -> Iterator[Problem]:
    law = content.assessor
    if law is None:
        return
    if not any(e.id == law.visits_on for e in calendar.events):
        yield Problem("assessor.visits_on", "unknown_id")
    scenes = {s.id for s in content.scenes}
    yield from (Problem(f"assessor.stages[{i}].scene", "unknown_id") for i, s in enumerate(law.stages)
                if s.scene not in scenes)
    if law.warning is not None and law.warning not in scenes:
        yield Problem("assessor.warning", "unknown_id")
    stages, lines = {s.id for s in law.stages}, {x.id for x in content.lines}
    for i, sign in enumerate(law.signs):
        if sign.start not in stages:
            yield Problem(f"assessor.signs[{i}].from", "unknown_id")
        if sign.line not in lines:
            yield Problem(f"assessor.signs[{i}].line", "unknown_id")
