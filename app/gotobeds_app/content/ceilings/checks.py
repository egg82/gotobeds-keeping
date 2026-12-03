"""Each working's case sizes against its size plan (`workings/ceilings.json` in the content data, which says who may
change it; a data directory without one is not checked).

A case's size is the pieces it opens with: diagnosis features, bottle items, threading charms, forgetting herbs, and
for a releasing its live charms at the start with every earlier case on its ring released (`starts.py`). The plan
lists each working's cases in order, each row `{"case", "pieces"}`; a releasing's row may name another start it can
meet by its `settled` subjects. A row over its working's ceiling carries a `reason`. A row whose case is not built yet
is not checked (the readout lists it).

Problems, at `<kind>.<case id>` (`cases`, `callings`, `threadings`, `unthreadings`, `forgettings`): `unplanned` for a
built case with no row; `off_plan` for a case or named start whose size is not its row's, detail `<built>!=<planned>`
(`-` when a named start can't be met) and, for a named start, `settled=<subject ids>`; `over_ceiling` for a row over
the ceiling with no `reason`, or a start a releasing can meet that no row names over the ceiling, detail
`<count>><ceiling>` and `settled=<subject ids>`; `duplicate_id` for a second row naming the same case and start;
`too_many_conditions` for a diagnosis case with more conditions than the plan's `diagnosis_conditions`, detail
`<count>><ceiling>`."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Content
from ...minigames import diagnosis, forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading
from .starts import met_counts

CEILINGS_FILE = Path(__file__).parents[1] / "data" / "workings" / "ceilings.json"
PATHS = {"diagnosis": "cases", "bottle": "callings", "threading": "threadings", "unthreading": "unthreadings",
         "forgetting": "forgettings"}

type Key = tuple[str, str, tuple[str, ...] | None]
"""(working, case id, settled subject ids of a named start, or None for the case's own row)."""


@cache
def shipped() -> dict[str, Any]:
    return json.loads(CEILINGS_FILE.read_text(encoding="utf-8"))


def built(content: Content, cases: Mapping[str, diagnosis.Case], callings: Mapping[str, BottleCalling],
          threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
          forgettings: Mapping[str, forget.Case]) -> dict[Key, int]:
    """Every built case's size under its own row's key, and each releasing's every other start it can meet."""
    out: dict[Key, int] = {}
    out |= {("diagnosis", k, None): len(c.features) for k, c in cases.items()}
    out |= {("bottle", k, None): len(c.case.items) for k, c in callings.items()}
    out |= {("threading", k, None): len(c.charms) for k, c in threadings.items()}
    for k, (done, counts) in met_counts(content, unthreadings).items():
        out |= {("unthreading", k, None if s == done else s): n for s, n in counts.items()}
    out |= {("forgetting", k, None): len(c.herbs) for k, c in forgettings.items()}
    return out


def rows(law: Mapping[str, Any]) -> Iterator[tuple[Key, Mapping[str, Any]]]:
    """Each plan row with its key, in working then plan order."""
    for working, planned in law["plan"].items():
        for row in planned:
            settled = row.get("settled")
            yield (working, row["case"], None if settled is None else tuple(settled)), row


def _where(key: Key) -> tuple[str, tuple[str, ...]]:
    working, case_id, settled = key
    return f"{PATHS[working]}.{case_id}", () if settled is None else (f"settled={','.join(settled)}",)


def check_ceilings(content: Content, cases: Mapping[str, diagnosis.Case], callings: Mapping[str, BottleCalling],
                   threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                   forgettings: Mapping[str, forget.Case], law: Mapping[str, Any]) -> tuple[Problem, ...]:
    """Every problem (module docstring) against the plan `law`: its rows in order, then the built cases and starts no
    row names."""
    sizes = built(content, cases, callings, threadings, unthreadings, forgettings)
    ids: dict[str, Mapping[str, object]] = {"diagnosis": cases, "bottle": callings, "threading": threadings,
                                            "unthreading": unthreadings, "forgetting": forgettings}
    found: list[Problem] = []
    planned: set[Key] = set()
    for key, row in rows(law):
        where, start = _where(key)
        ceiling = law["ceilings"][key[0]]
        if key in planned:
            found.append(Problem(where, "duplicate_id", start))
        planned.add(key)
        if row["pieces"] > ceiling and "reason" not in row:
            found.append(Problem(where, "over_ceiling", (f"{row['pieces']}>{ceiling}", *start)))
        if key[1] in ids[key[0]] and sizes.get(key) != row["pieces"]:
            found.append(Problem(where, "off_plan", (f"{sizes.get(key, '-')}!={row['pieces']}", *start)))
    for key, n in sizes.items():
        where, start = _where(key)
        if key[2] is None and key not in planned:
            found.append(Problem(where, "unplanned"))
        elif key[2] is not None and key not in planned and n > law["ceilings"][key[0]]:
            found.append(Problem(where, "over_ceiling", (f"{n}>{law['ceilings'][key[0]]}", *start)))
    most = law["diagnosis_conditions"]
    found += [Problem(f"cases.{k}", "too_many_conditions", (f"{len(c.conditions)}>{most}",))
              for k, c in cases.items() if len(c.conditions) > most]
    return tuple(found)
