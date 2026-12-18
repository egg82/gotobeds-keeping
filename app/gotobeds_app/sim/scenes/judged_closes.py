"""Which nightly job shows that each scene of the endings' close (`closes.py`) comes. `judged_closes.json` names each scene
once, in one of two lists:

- `reach`: the scenes 10 or more of the policies' runs show, each with how many did when it was listed, over `seeds` seeds.
  The `--reach` job plays those runs to the end card anyway, so there each must come in at least one (`close_failures`).
- `steered`: the rest, which the `--endings` job searches for (`endings.py`).

```
{"seeds": seeds, "reach": {scene id: runs}, "steered": [scene id, ...]}
```"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..run import Failure
from ..violation import BRANCH_REACHABLE, Violation

JUDGED_FILE = Path(__file__).with_name("judged_closes.json")


@dataclass(frozen=True)
class JudgedCloses:
    seeds: int
    """The seeds the `reach` counts were measured over."""
    reach: dict[str, int]
    steered: frozenset[str]


def load_judged_closes(path: Path = JUDGED_FILE) -> JudgedCloses:
    data = json.loads(path.read_text())
    return JudgedCloses(int(data["seeds"]), {str(s): int(n) for s, n in data["reach"].items()}, frozenset(str(s) for s in data["steered"]))


def close_failures(shown: Mapping[str, int], seeds: int, judged: JudgedCloses) -> list[Failure]:
    """A failure for each `reach` scene none of the sweep's runs showed (`shown`, runs per scene); none when `seeds` is not
    the count the list was measured over."""
    if seeds != judged.seeds:
        return []
    return [Failure(0, "reach", Violation(BRANCH_REACHABLE, f"{s} came in no run of the sweep; {n} runs showed it when it was listed"), ())
            for s, n in judged.reach.items() if not shown.get(s)]
