"""Holding a customer's visit past a day, so a scene that waits on it unmet comes first and the visit after it. Who comes
in a slot is the seed's (`engine/counter/customers.py`), so no move of the player holds a visit: the run is played on the
first seed whose draw brings the visit after the day."""

from gotobeds_app.engine import World, coming, is_customer, placed_day
from gotobeds_app.engine.day import Slot

AFTER = "after:"
"""The state of an aim that holds a visit past a day: `after:<day>`. The player makes no move for it."""

SEEDS = 200
"""How many seeds from the first are tried for a draw that brings the visit late enough."""


def after_aims(world: World, scenes: list[str]) -> tuple[tuple[str, str], ...]:
    """For each of `scenes`, each customer visit its `when` names, held past the day the scene is placed on."""
    out: list[tuple[str, str]] = []
    for scene in (world.content.scene_by_id.get(s) for s in scenes):
        day = None if scene is None else placed_day(world.content, scene.id)
        if day is not None and scene is not None and scene.when is not None:
            out += [(c.beat, f"{AFTER}{day}") for c in scene.when.conditions if c.beat is not None and is_customer(world, c.beat)]
    return tuple(out)


def came_on(world: World, seed: int, visit: str) -> int | None:
    """The day `visit` comes to the counter on `seed`'s draw, or None if it never does."""
    return next((d.day for d in world.content.days.played for s in (Slot.MORNING, Slot.AFTERNOON)
                 if visit in coming(world, seed, d.day, s)), None)


def seed_after(world: World, aims: tuple[tuple[str, str], ...], first: int) -> int:
    """The first seed from `first` whose draw brings every visit the `after:` aims name after its day. A `ValueError` when
    none of `SEEDS` does."""
    held = [(b, int(s.removeprefix(AFTER))) for b, s in aims if s.startswith(AFTER)]
    for seed in range(first, first + SEEDS):
        if all((day := came_on(world, seed, b)) is not None and day > after for b, after in held):
            return seed
    raise ValueError(f"no seed from {first} brings {[b for b, _ in held]} past the days {[a for _, a in held]}")
