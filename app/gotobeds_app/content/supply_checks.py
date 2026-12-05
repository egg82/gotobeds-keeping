"""The load-time check that accepted work's ingredients are offered in time (docs/decisions/days.md, "The game is
deterministic; chance decides flavour only"; the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine import Calendar, Content, World, short_between
from .problem import Problem


def _placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def check_supply(content: Content, calendar: Calendar) -> Iterator[Problem]:
    world = World(calendar, content)
    placed = _placed_days(content)
    for i, v in enumerate(content.visits):
        day = placed.get(v.id)
        if day is None or v.due_in_days is None:
            continue
        for k, r in v.on_outcome.items():
            if r.hands_over is None:
                continue
            short = short_between(world, r.hands_over, day, day + v.due_in_days)
            if short:
                yield Problem(f"visits[{i}].on_outcome.{k}.hands_over", "not_offered_in_time", short)
