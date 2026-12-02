"""The load-time check that every forgetting can be paid for on its day (`afford_held.json` beside it holds the cases that
cannot yet, each with the issue that brings it in reach).

A forgetting costs a memory per herb it burns, and a memory is a recipe the shopkeeper has made (`engine/standing/costs.py`).
`recipes_offered(world, day)` is what a player on no patron's route can have made by `day`: each recipe known by then
that makes something (no kept input, `engine.stopped`) and whose every input is offered (`engine.offered`: the herb bed,
a calendar event or an ungated trade visit, never a patron's terms) on some day up to it.

`check_affordable(content, calendar, forgettings)`, per visit reply naming a forgetting case, the visit placed on a played
day: `unaffordable` at `visits[i].on_outcome.<k>.forgets`, detail `<fewest>><recipes>`, when the case's fewest-memories
plan (`forget.fewest_memories`) burns more herbs than `recipes_offered` on the visit's day and the case is not held; and
`held_affordable` there, detail `<fewest><=<recipes>`, for a held case that is now in reach (its line goes). A held line
naming a case this content does not reach is not checked."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Calendar, Content, World, offered, stopped
from ...minigames import forget
from ..problem import Problem

HELD_FILE = Path(__file__).with_name("afford_held.json")


@cache
def shipped_held() -> dict[str, Any]:
    return json.loads(HELD_FILE.read_text(encoding="utf-8"))


def recipes_offered(world: World, day: int) -> tuple[str, ...]:
    """The ids of the recipes a player on no patron's route can have made by `day`, in content order."""
    first: dict[str, int | None] = {}

    def by(item: str) -> bool:
        if item not in first:
            first[item] = next((d for d in range(1, day + 1) if offered(world, item, d)), None)
        return first[item] is not None

    return tuple(r.id for r in world.content.recipes
                 if r.known_day <= day and not stopped(world, r) and all(by(x) for x, _ in r.inputs))


def _placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def _problems(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
              held: frozenset[str]) -> Iterator[Problem]:
    world, placed = World(calendar, content), _placed_days(content)
    for i, v in enumerate(content.visits):
        day = placed.get(v.id)
        for k, reply in v.on_outcome.items():
            case = forgettings.get(reply.forgets or "")
            if day is None or case is None:
                continue
            fewest, recipes = forget.fewest_memories(case) or 0, len(recipes_offered(world, day))
            where = f"visits[{i}].on_outcome.{k}.forgets"
            if fewest > recipes and reply.forgets not in held:
                yield Problem(where, "unaffordable", (f"{fewest}>{recipes}",))
            elif fewest <= recipes and reply.forgets in held:
                yield Problem(where, "held_affordable", (f"{fewest}<={recipes}",))


def check_affordable(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
                     data: Mapping[str, Any] | None = None) -> tuple[Problem, ...]:
    """Every problem (module docstring), in visit then reply order; `data` stands in for `afford_held.json`."""
    law = shipped_held() if data is None else data
    return tuple(_problems(content, calendar, forgettings, frozenset(h["case"] for h in law["held"])))
