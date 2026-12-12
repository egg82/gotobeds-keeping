"""A held list of beats no steered run reaches yet, each with its follow-up issue: a list that may only shrink
(docs/decisions/trust.md, "Every way and ending has two routes", for the floor's own). A held beat that comes fails too,
until its line is removed, and so does a held beat the check no longer looks for.

```
{"held": [{"beat": beat id, "issue": issue number}, ...]}
```"""

import json
from pathlib import Path

from ..branches.check import Branch
from ..run import Failure
from ..violation import BRANCH_REACHABLE, Violation


def load_held(path: Path) -> dict[str, int]:
    return {str(h["beat"]): int(h["issue"]) for h in json.loads(path.read_text())["held"]}


def judged(branches: tuple[Branch, ...], held: dict[str, int], player: str) -> tuple[Failure, ...]:
    """Each branch's runs' broken invariants, a failure for each that did not come and is not held, and one for each
    held beat that came or that is not among `branches`."""
    broken = [f for b in branches for f in (b.run.failures if b.beat in held else b.failures)]
    return (*broken, *held_failures({b.beat: b.came for b in branches}, held, player))


def held_failures(came: dict[str, bool], held: dict[str, int], player: str) -> tuple[Failure, ...]:
    """A failure for each held beat that came, and for each that is not among `came`, the beats checked."""
    out = [f"{b} is held under #{n} and came" for b, n in held.items() if came.get(b)]
    out += [f"{b} is held under #{n} and is not checked" for b, n in held.items() if b not in came]
    return tuple(Failure(0, player, Violation(BRANCH_REACHABLE, d), ()) for d in out)
