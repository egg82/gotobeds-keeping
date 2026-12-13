"""A pull request's slice of the sweep and the route floor (`--slice FILE`): of each kind of steered run (the part of its
name before the first colon: `branch`, `trust`, `name`, `pace`, `assessor`, a floor target's `way`, `taking`; a bare
name is an ending), the first in content order plays, plus up to a cap of runs the pull request touches: a run
naming an id whose entry changed (`tools/touched.py` reads the ids from the diff of each changed JSON file), and every run
of a kind whose own module changed (`KIND_MODULES`). The cap keeps the leg near half its 3-minute timeout: `SWEEP_CAP`
steered runs, or `FLOOR_CAP` floor targets and takings, which cost far more (a way plays every route). The touched runs
past it are left to the nightly, which plays every run, and counted by kind on `sim.slice_left` lines. A slice cannot ask
whether any run reached something, so `main.py` leaves those checks unjudged and counts them too."""

import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

SIM = "app/gotobeds_app/sim/"
SWEEP_CAP = 24
FLOOR_CAP = 2
_BRANCH = (f"{SIM}branches/check.py", f"{SIM}branches/steer.py")
_FLOOR = (f"{SIM}branches/floor.py", f"{SIM}branches/floor_runs.py", f"{SIM}branches/routes.json", f"{SIM}branches/floor_held.json")
KIND_MODULES: dict[str, tuple[str, ...]] = {
    **{k: _BRANCH for k in ("branch", "trust", "asked", "terms", "hold", "fate")},
    "term": (f"{SIM}branches/term_bands.py", f"{SIM}branches/terms.py"),
    "name": (f"{SIM}branches/names.py",),
    "pace": (f"{SIM}story/pace.py", f"{SIM}story/pace_held.json"),
    "marks": (f"{SIM}story/marks.py", f"{SIM}story/marks_floor.json"),
    "assessor": (f"{SIM}scenes/assessor.py", f"{SIM}scenes/assessor_held.json"),
    "ending": _FLOOR,
    "way": _FLOOR,
    "taking": (f"{SIM}branches/takings/",),
}


@dataclass(frozen=True)
class Touched:
    paths: tuple[str, ...] = ()
    ids: frozenset[str] = frozenset()


def read(path: Path) -> Touched:
    raw = json.loads(path.read_text())
    return Touched(tuple(str(p) for p in raw["paths"]), frozenset(str(i) for i in raw["ids"]))


def kind(name: str) -> str:
    return name.partition(":")[0] if ":" in name else "ending"


@dataclass
class Slice:
    touched: Touched
    cap: int
    kept: int = 0
    met: int = 0
    added: int = 0
    left: Counter[str] = field(default_factory=Counter[str])

    def touches(self, name: str) -> bool:
        modules = KIND_MODULES.get(kind(name), ())
        return bool(self.touched.ids & set(name.split(":")[1:])) or any(p.startswith(modules) for p in self.touched.paths if modules)

    def keep(self, names: Sequence[str]) -> list[int]:
        """The positions in `names`, one call's runs, that the slice plays: the first of each kind and the touched ones
        while the cap allows."""
        first: dict[str, int] = {}
        for i, name in enumerate(names):
            first.setdefault(kind(name), i)
        chosen = set(first.values())
        for i, name in enumerate(names):
            if i in chosen or not self.touches(name):
                continue
            if self.added < self.cap:
                chosen.add(i)
                self.added += 1
            else:
                self.left[kind(name)] += 1
        self.met += len(names)
        self.kept += len(chosen)
        return sorted(chosen)
