"""How often each aimed policy row reaches its ending may not fall below its floor in `reach_floor.json`, measured over
the floor's own seeds (`--reach --seeds N`, the nightly's N). The floor only tightens: it is raised to a better
measured share, never lowered to meet a worse one. A run with another count of seeds is not checked, and says so."""

import json
from pathlib import Path

from ..run import Failure
from ..violation import REACH_FLOOR, Violation
from .runs import Measured

FLOOR_FILE = Path(__file__).with_name("reach_floor.json")


def load_reach_floor(path: Path = FLOOR_FILE) -> tuple[int, dict[str, float]]:
    """The seeds the floor was measured over, and per aimed row (`policy:ending`) the least share of its runs, in percent,
    that reach that ending."""
    data = json.loads(path.read_text())
    return int(data["seeds"]), {str(k): float(v) for k, v in data["floor"].items()}


def aimed_share(measured: Measured) -> float:
    """The percent of `measured`'s runs that reach the ending it aims at."""
    assert measured.aim is not None
    return round(100 * measured.reach.endings[measured.aim] / measured.reach.runs, 1)


def reach_failures(found: list[Measured], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
    """A failure for each aimed row whose share is below its floor or that has none, and for each floor naming no row
    played; none when `seeds` is not the floor's."""
    floor_seeds, held = floor
    if seeds != floor_seeds:
        return []
    aimed = {f"{m.policy.name}:{m.aim}": m for m in found if m.aim is not None}
    out = [f"{row} reaches its ending in {aimed_share(m)} percent of {m.reach.runs} runs, below its floor of {held[row]}"
           for row, m in aimed.items() if row in held and aimed_share(m) < held[row]]
    out += [f"{row} has no floor in reach_floor.json" for row in aimed.keys() - held.keys()]
    out += [f"reach_floor.json names {row}, which no policy aims at" for row in held.keys() - aimed.keys()]
    return [Failure(0, "reach", Violation(REACH_FLOOR, detail), ()) for detail in out]
