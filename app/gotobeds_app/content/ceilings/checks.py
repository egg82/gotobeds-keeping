"""Each working's piece count against its ceiling (`ceilings.json` beside it, which says who may raise one).

A case's count is the pieces it opens with: diagnosis features, bottle items, threading charms, forgetting herbs, and
for a releasing its live charms (`unthread_checks.live_charms`), worst over every start the ring's earlier cases can
leave (`unthread_checks.worst_in_play`).

Problems, at `<kind>.<case id>` (`cases`, `callings`, `threadings`, `unthreadings`, `forgettings`): `over_ceiling` for a
case over its working's ceiling that is not held, or over the count it is held at, detail `<count>>` and the ceiling;
`held_under_ceiling` for a held case now at or under it (its line goes), and `held_count_stale` for a held case still
over but below its held count (lower the line). A held line naming a case this content does not have is not checked."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Content
from ...minigames import diagnosis, forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthread_checks import worst_in_play
from ..unthreadings import Unthreading

CEILINGS_FILE = Path(__file__).with_name("ceilings.json")
PATHS = {"diagnosis": "cases", "bottle": "callings", "threading": "threadings", "unthreading": "unthreadings",
         "forgetting": "forgettings"}


@cache
def shipped() -> dict[str, Any]:
    return json.loads(CEILINGS_FILE.read_text(encoding="utf-8"))


def _counts(content: Content, cases: Mapping[str, diagnosis.Case], callings: Mapping[str, BottleCalling],
            threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
            forgettings: Mapping[str, forget.Case]) -> Iterator[tuple[str, str, int]]:
    yield from (("diagnosis", k, len(c.features)) for k, c in cases.items())
    yield from (("bottle", k, len(c.case.items)) for k, c in callings.items())
    yield from (("threading", k, len(c.charms)) for k, c in threadings.items())
    yield from (("unthreading", k, n) for k, n in worst_in_play(content, unthreadings).items())
    yield from (("forgetting", k, len(c.herbs)) for k, c in forgettings.items())


def check_ceilings(content: Content, cases: Mapping[str, diagnosis.Case], callings: Mapping[str, BottleCalling],
                   threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                   forgettings: Mapping[str, forget.Case], data: Mapping[str, Any] | None = None) -> tuple[Problem, ...]:
    """Every problem (module docstring), in working then data order."""
    law = shipped() if data is None else data
    held = {(h["working"], h["case"]): h["in_play"] for h in law["held"]}
    found: list[Problem] = []
    for working, case_id, count in _counts(content, cases, callings, threadings, unthreadings, forgettings):
        ceiling, at = law["ceilings"][working], held.get((working, case_id))
        where = f"{PATHS[working]}.{case_id}"
        if count > ceiling and (at is None or count > at):
            found.append(Problem(where, "over_ceiling", (f"{count}>{ceiling}",)))
        elif at is not None and count <= ceiling:
            found.append(Problem(where, "held_under_ceiling", (f"{count}<={ceiling}",)))
        elif at is not None and count < at:
            found.append(Problem(where, "held_count_stale", (f"{count}<{at}",)))
    return tuple(found)
