"""The Assessor's references across kinds (docs/decisions/marsh.md, "The Assessor reads the chalk"): what `check_content` reads
of `assessor.json` beyond its own format."""

from collections.abc import Iterator

from ...engine import Calendar, Content
from ..problem import Problem


def check_stages(content: Content, calendar: Calendar) -> Iterator[Problem]:
    law = content.assessor
    if law is None:
        return
    if not any(e.id == law.visits_on for e in calendar.events):
        yield Problem("assessor.visits_on", "unknown_id")
    scenes, stages, lines = {s.id: s for s in content.scenes}, {s.id for s in law.stages}, {x.id for x in content.lines}
    if law.unmet is not None and law.unmet.until not in scenes:
        yield Problem("assessor.unmet.until", "unknown_id")
    named = [(f"assessor.stages[{i}].scene", s.scene) for i, s in enumerate(law.stages)]
    yield from (Problem(where, "unknown_id") for where, scene in [*named, ("assessor.warning", law.warning), ("assessor.call", law.call)]
                if scene is not None and scene not in scenes)
    for i, sign in enumerate(law.signs):
        refs = (("from", sign.start, stages), ("line", sign.line, lines), ("instead_of", sign.instead_of, lines))
        yield from (Problem(f"assessor.signs[{i}].{k}", "unknown_id") for k, v, known in refs if v is not None and v not in known)
    for i, stage in enumerate(law.stages):
        scene = scenes.get(stage.scene)
        if stage.found is None or scene is None:
            continue
        if stage.found.after not in scene.lines:
            yield Problem(f"assessor.stages[{i}].found.after", "unknown_id")
        yield from (Problem(f"assessor.stages[{i}].found.lines[{j}]", "unknown_id") for j, x in enumerate(stage.found.lines) if x not in lines)


def item_speakers(content: Content) -> list[tuple[str, tuple[str, ...], set[str]]]:
    """The lines each stage's `found` adds, spoken by the shop or its scene's cast, as a scene's own lines are."""
    law, scenes = content.assessor, {s.id: s for s in content.scenes}
    return [(f"assessor.stages[{i}].found", s.found.lines, set(scenes[s.scene].cast)) for i, s in enumerate(law.stages if law else ())
            if s.found is not None and s.scene in scenes]
