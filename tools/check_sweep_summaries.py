"""The other half of `python -m gotobeds_app.sim --shard I/N --summary FILE`: every sweep shard writes its summary
(`app/gotobeds_app/sim/sweep/summary.py`), and this takes those files and fails when the shards do not play every steered
run exactly once, on each run played in parts that no part brought, and on each failure of a check that asks whether anything reached something (a visit, a case, a feast
line) that every shard reports, since then no shard's runs reached it. It needs no content and no database.

    python tools/check_sweep_summaries.py sweep-1/summary.json sweep-2/summary.json ..."""

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Leg:
    shard: str
    runs: list[str]
    owned: list[str]
    absent: list[str]
    groups: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    missed: dict[str, str] = field(default_factory=dict[str, str])


def read(text: str) -> Leg:
    raw = json.loads(text)
    return Leg(str(raw["shard"]), [str(x) for x in raw["runs"]], [str(x) for x in raw["owned"]], [str(x) for x in raw["absent"]],
               {str(g): [str(u) for u in us] for g, us in raw.get("groups", {}).items()},
               {str(u): str(d) for u, d in raw.get("missed", {}).items()})


def problems(legs: list[Leg]) -> list[str]:
    """What is wrong with the legs' summaries taken together, in the order found."""
    counts = {leg.shard.partition("/")[2] for leg in legs}
    indexes = sorted(int(leg.shard.partition("/")[0]) for leg in legs)
    if indexes != list(range(1, len(legs) + 1)) or counts != {str(len(legs))}:
        return [f"shards {[leg.shard for leg in legs]} are not every shard of one split"]
    every = legs[0].runs
    found: list[str] = []
    if not every or any(leg.runs != every for leg in legs):
        found.append("the shards do not agree on the steered runs, or there are none")
    played = sorted(name for leg in legs for name in leg.owned)
    found += [f"{name}: played {played.count(name)} times for {every.count(name)} runs" for name in sorted(set(every) | set(played))
              if played.count(name) != every.count(name)]
    unreached = set(legs[0].absent)
    for leg in legs[1:]:
        unreached &= set(leg.absent)
    return found + sorted(unreached) + unbrought(legs)


def unbrought(legs: list[Leg]) -> list[str]:
    """Each run played in parts that no part brought: every part of it missed, in whichever shard played it."""
    groups = legs[0].groups
    missed = {unit: detail for leg in legs for unit, detail in leg.missed.items()}
    if any(leg.groups != groups for leg in legs):
        return ["the shards do not agree on the runs played in parts"]
    return [missed[units[0]] for units in groups.values() if all(u in missed for u in units)]


def main(paths: list[str]) -> int:
    if not paths:
        print("no sweep summaries", flush=True)
        return 1
    found = problems([read(Path(p).read_text()) for p in paths])
    for line in found:
        print(line, flush=True)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
