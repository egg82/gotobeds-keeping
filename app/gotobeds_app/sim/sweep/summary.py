"""What a sweep shard writes for `tools/check_sweep_summaries.py` (`--summary`): its shard, the name of every steered run
and those it played, and the failures of the checks that ask whether anything reached something, as each message. Such a
failure stands only if every shard has it (no shard's runs reached it). A run played in parts (`scenes/parts.py`) adds its
`groups`, each group's parts, and the parts this shard played that did not `missed`: the run did not come if every part missed."""

import json
from pathlib import Path

from ..run import Failure
from .shard import Shard, parts, recorded


def write(path: Path, shard: Shard, absent: list[Failure]) -> None:
    every, owned = recorded()
    groups, missed = parts()
    path.write_text(json.dumps({"shard": str(shard), "runs": every, "owned": owned,
                                "absent": [f.violation.detail for f in absent], "groups": groups, "missed": missed}))
