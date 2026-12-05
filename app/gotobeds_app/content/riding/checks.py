"""The checks on the riding scenes (`days.riding`, `content/__init__.py`): each must come only once, and only while a
condition of its own holds, so a sign cannot ride on every morning (docs/decisions/marsh.md, "A regular's sign rides
along when its condition first holds")."""

from collections.abc import Iterator

from ...engine import Content
from ..problem import Problem


def check_riding(content: Content) -> Iterator[Problem]:
    scenes = {s.id: s for s in content.scenes}
    villagers = {v.id for v in content.villagers}
    for i, ride in enumerate(content.days.riding):
        where = f"days.riding[{i}]"
        if ride.villager is not None and ride.villager not in villagers:
            yield Problem(f"{where}.villager", "unknown_id")
        scene = scenes.get(ride.scene)
        if scene is None:
            continue
        found = scene.when.conditions if scene.when is not None else ()
        if not any(c.beat == scene.id and "unmet" in c.states for c in found):
            yield Problem(f"{where}.scene", "ride_without_once")
        if not any(c.beat != scene.id for c in found):
            yield Problem(f"{where}.scene", "ride_without_condition")
