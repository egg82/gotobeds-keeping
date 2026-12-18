"""The visits a steered run can aim at: a patron's diagnosis and ask visits placed on or before a day, and the visits a
`when` waits on."""

from gotobeds_app.engine import Visit, When, World

LET_GO = {"diagnosis": "none", "ask": "left"}
"""The aim that leaves a patron's visit unserved, by kind: it moves no trust."""


def placed_days(world: World) -> dict[str, int]:
    """The played day each placed beat is on."""
    return {b: d.day for d in world.content.days.played for beats in d.beats.values() for b in beats}


def placed_before(world: World, patron: str, day: int) -> tuple[Visit, ...]:
    days = placed_days(world)
    return tuple(v for v in world.content.visits
                 if v.villager == patron and v.kind in LET_GO and days.get(v.id, day + 1) <= day)


def visits_behind(world: World, whens: list[When]) -> frozenset[str]:
    """The visits whose result one of `whens` reads: the beat it names, or, for a scene, the visits that scene's `when`
    waits on, up the chain."""
    found: set[str] = set()
    seen: set[str] = set()
    queue = list(whens)
    while queue:
        for c in queue.pop().conditions:
            beat = c.beat or ""
            if beat in world.content.visit_by_id:
                found.add(beat)
            elif beat not in seen and (scene := world.content.scene_by_id.get(beat)) is not None and scene.when:
                seen.add(beat)
                queue.append(scene.when)
    return frozenset(found)
