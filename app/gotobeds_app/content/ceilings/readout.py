"""The size plan's spread readout, planned against built per working; printed by the simulator's `--reach`, never a
failure (the check is `checks.py`)."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .checks import Key, rows


@dataclass(frozen=True)
class Spread:
    """One working. `rows` each plan row as (case, settled subjects of a named start or None, planned, built or None
    for a case not built yet); `sizes` how many built rows open at each size; `at_ceiling` and `over` count built rows;
    `unbuilt` the rows whose case is not built yet."""
    working: str
    ceiling: int
    rows: tuple[tuple[str, tuple[str, ...] | None, int, int | None], ...]
    sizes: tuple[tuple[int, int], ...]
    at_ceiling: int
    over: int
    unbuilt: int


def spread(law: Mapping[str, Any], sizes: Mapping[Key, int]) -> list[Spread]:
    """Each working's `Spread`, in the plan's order."""
    out: list[Spread] = []
    for working in law["plan"]:
        ceiling = law["ceilings"][working]
        mine = [(key[1], key[2], int(row["pieces"]), sizes.get(key)) for key, row in rows(law) if key[0] == working]
        made = [n for *_, n in mine if n is not None]
        out.append(Spread(working, ceiling, tuple(mine), tuple(sorted(Counter(made).items())),
                          sum(n == ceiling for n in made), sum(n > ceiling for n in made), len(mine) - len(made)))
    return out
