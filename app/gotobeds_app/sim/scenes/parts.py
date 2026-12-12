"""A scene whose candidate search is long is searched in parts, so the nightly's legs can share it. The scene's candidates,
in order, are cut into `count` runs of equal length; a part plays its run until a candidate brings the beat, and the scene
came if any part did. `endings_split.json` names the scenes cut and into how many parts; only a sharded sweep cuts them
(`sweep/shard.py`), whole it plays each scene in one search.

```
{"parts": {beat id: parts}, ...}
```"""

import json
from dataclasses import dataclass
from pathlib import Path

from gotobeds_app.engine import When

from ..branches.check import Branch

SPLIT_FILE = Path(__file__).with_name("endings_split.json")


@dataclass(frozen=True)
class Part:
    beat: str
    day: int
    when: When
    index: int = 0
    count: int = 1

    @property
    def name(self) -> str:
        """The name the shard hashes, and the summary lists once for each part."""
        return f"ending:{self.beat}" if self.count == 1 else f"ending:{self.beat}:{self.index + 1}/{self.count}"

    def span(self, total: int) -> slice:
        """The part's run of `total` candidates."""
        size = -(-total // self.count)
        return slice(self.index * size, (self.index + 1) * size)


@dataclass(frozen=True)
class PartBranch(Branch):
    part: str = ""
    """The name of the part of the scene's search this branch is; empty when the scene was searched whole."""


def load_split(path: Path = SPLIT_FILE) -> dict[str, int]:
    return {str(b): int(n) for b, n in json.loads(path.read_text())["parts"].items()}


def parted(beats: list[tuple[str, int, When]], split: dict[str, int]) -> list[Part]:
    """Each beat as its parts, or as one when it is not in `split`."""
    return [Part(b, d, w, i, split.get(b, 1)) for b, d, w in beats for i in range(split.get(b, 1))]
