"""The load-time check that every burning's herb-bed plants can be sourced in time (`bound_held.json` beside it holds the
replies that cannot yet, each with the finding that names it). A bundle spends one of each plant it binds whatever it lights
(`forget.Case.binds`), so a burning taken on needs them by the time it is burnt, with one sourcing a day and never
more of a plant than the shelf's cap lets it hold (`engine.unsourced`): a forgetting from the day it is asked through its due day, a smoke on the day it is asked, since it is
bound there and then at the counter. The herb bed counts on every afternoon of that window, a day the story does not fill
included, because the engine keeps such an afternoon while an owed forgetting is short of a plant the bed brings
(`engine/supply/source.py`, `feeds_owed`).

`check_bound(content, calendar, forgettings)`, per visit reply naming a forgetting (`forgets`) or performing a smoke
(`daylight` of kind "smoke"), the visit placed on a played day: `not_sourced_in_time` at `visits[i].on_outcome.<k>.forgets`
(`.daylight` for a smoke), detail the plants no sourcing brings in time, for a reply that is not held; `held_sourced` there
for a held reply now sourced (its line goes); and `guided_held` there for a held reply whose case is guided: a guided First
cannot be refused, so it is never held. A held line naming a reply this content does not reach is not checked."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Calendar, Content, World, counted, unsourced
from ...minigames import forget
from ..problem import Problem

HELD_FILE = Path(__file__).with_name("bound_held.json")


@cache
def shipped_held() -> dict[str, Any]:
    return json.loads(HELD_FILE.read_text(encoding="utf-8"))


def _placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def _problems(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
              held: frozenset[tuple[str, str]]) -> Iterator[Problem]:
    world, placed = World(calendar, content), _placed_days(content)
    for i, v in enumerate(content.visits):
        day = placed.get(v.id)
        for k, reply in v.on_outcome.items():
            form = reply.daylight
            smoke = reply.forgets is None and form is not None and form.kind == "smoke"
            case = forgettings.get(reply.forgets or (form.case if smoke and form is not None else ""))
            if day is None or case is None:
                continue
            last = day if smoke else day + (v.due_in_days or 0)
            short = unsourced(world, counted(case.binds), day, last)
            where = f"visits[{i}].on_outcome.{k}.{'daylight' if smoke else 'forgets'}"
            if (v.id, k) in held and case.guide is not None:
                yield Problem(where, "guided_held", (case.id,))
            elif short and (v.id, k) not in held:
                yield Problem(where, "not_sourced_in_time", short)
            elif not short and (v.id, k) in held:
                yield Problem(where, "held_sourced", (case.id,))


def check_bound(content: Content, calendar: Calendar, forgettings: Mapping[str, forget.Case],
                data: Mapping[str, Any] | None = None) -> tuple[Problem, ...]:
    """Every problem (module docstring), in visit then reply order; `data` stands in for `bound_held.json`."""
    law = shipped_held() if data is None else data
    return tuple(_problems(content, calendar, forgettings, frozenset((h["visit"], h["outcome"]) for h in law["held"])))
