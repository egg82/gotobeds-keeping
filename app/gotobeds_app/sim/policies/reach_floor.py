"""How often each aimed policy row reaches its ending may not fall below its floor in `reach_floor.json`, judged over
the floor's own seeds (`--aims --seeds N`, in the nightly's `aims` job). A floor is set from a 1,000-seed measurement and
changes only with a new one, and lowering one needs the owner's yes (docs/decisions/trust.md, "Every way and ending has two
routes"). A run with another count of seeds is not checked, and says so."""

import json
from pathlib import Path

from ..run import Failure
from ..violation import REACH_FLOOR, Violation
from .runs import Measured

FLOOR_FILE = Path(__file__).with_name("reach_floor.json")


def load_reach_floor(path: Path = FLOOR_FILE) -> tuple[int, dict[str, float]]:
    """The seeds the floor is judged on, and per aimed row (`policy:ending`) the least share of its runs, in percent,
    that reach that ending."""
    data = json.loads(path.read_text())
    return int(data["seeds"]), {str(k): float(v) for k, v in data["floor"].items()}


def share(reached: int, runs: int) -> float:
    """The percent of `runs` that reach the ending, to a tenth."""
    return round(100 * reached / runs, 1)


def aimed_share(measured: Measured) -> float:
    """The percent of `measured`'s runs that reach the ending it aims at."""
    assert measured.aim is not None
    return share(measured.reach.endings[measured.aim], measured.reach.runs)


def aimed_counts(found: list[Measured]) -> dict[str, tuple[int, int]]:
    """Per aimed row (`policy:ending`), the runs that reached the ending it aims at and the runs played."""
    return {f"{m.policy.name}:{m.aim}": (m.reach.endings[m.aim], m.reach.runs) for m in found if m.aim is not None}


def exempt_counts(found: list[Measured]) -> dict[str, int]:
    """Per policy variant (`policy` or `policy:ending`), the acceptance forks its runs forgave for a book absence decided
    after the acceptance (`guarantee/exempt.py`)."""
    return {f"{m.policy.name}:{m.aim}" if m.aim is not None else m.policy.name: m.reach.exempt for m in found}


def floor_failures(rows: dict[str, tuple[int, int]], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
    """A failure for each aimed row (`aimed_counts`) whose share is below its floor or that has none, and for each floor
    naming no row played; none when `seeds` is not the floor's."""
    floor_seeds, held = floor
    if seeds != floor_seeds:
        return []
    out = [f"{row} reaches its ending in {share(reached, runs)} percent of {runs} runs, below its floor of {held[row]}"
           for row, (reached, runs) in rows.items() if row in held and share(reached, runs) < held[row]]
    out += [f"{row} has no floor in reach_floor.json" for row in rows.keys() - held.keys()]
    out += [f"reach_floor.json names {row}, which no policy aims at" for row in held.keys() - rows.keys()]
    return [Failure(0, "reach", Violation(REACH_FLOOR, detail), ()) for detail in out]


def reach_failures(found: list[Measured], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
    """`floor_failures` of the rows `found` played."""
    return floor_failures(aimed_counts(found), seeds, floor)
