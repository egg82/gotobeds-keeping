"""A patron's visits a steered run can aim at: diagnosis and ask visits placed on or before a day."""

from gotobeds_app.engine import Visit, World

LET_GO = {"diagnosis": "none", "ask": "left"}
"""The aim that leaves a patron's visit unserved, by kind: it moves no trust."""


def placed_days(world: World) -> dict[str, int]:
    """The played day each placed beat is on."""
    return {b: d.day for d in world.content.days.played for beats in d.beats.values() for b in beats}


def placed_before(world: World, patron: str, day: int) -> tuple[Visit, ...]:
    days = placed_days(world)
    return tuple(v for v in world.content.visits
                 if v.villager == patron and v.kind in LET_GO and days.get(v.id, day + 1) <= day)
