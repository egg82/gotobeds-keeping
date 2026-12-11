"""The other half of tools/check_capture.py when its job runs in shards: every shard writes the fixture paths it
captured (`--seen`), and this takes those files and fails on a committed fixture that none of them holds and BY_HAND
does not list. It needs no database. A shard that wrote no file, or a missing one, fails rather than passing on less.

    python tools/check_capture_orphans.py seen-1.json seen-2.json seen-3.json"""

import json
import sys
from pathlib import Path

from capture_sets import SHARDS, orphan_message, uncaptured


def main(paths: list[str]) -> int:
    if len(paths) != len(SHARDS):
        print(f"{len(paths)} seen files for {len(SHARDS)} shards", flush=True)
        return 1
    captured: set[str] = set()
    for path in paths:
        files = json.loads(Path(path).read_text())
        if not files:
            print(f"{path}: no captured fixtures", flush=True)
            return 1
        captured.update(files)
    orphans = uncaptured(captured)
    if orphans:
        print(orphan_message(orphans), flush=True)
    return 1 if orphans else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
