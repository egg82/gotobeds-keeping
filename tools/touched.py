"""What a change touches, for the slices CI's `sim-sweep`, `sim-floor` and `capture` play
(app/gotobeds_app/sim/sweep/slice.py, tools/capture_sets.py): every path changed from BASE to HEAD, and the id of every
entry that differs between the two in each changed JSON file under app/gotobeds_app/. An entry is any object with a
string "id", nested ones included; one added or removed counts. With no BASE it touches nothing. Prints one line of JSON.

    python3 tools/touched.py [BASE]"""

import json
import subprocess
import sys
from typing import Any, cast

DATA = "app/gotobeds_app/"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False)


def entries(value: Any, into: dict[str, list[str]]) -> dict[str, list[str]]:
    """Each id in `value` with the sorted JSON of every object carrying it."""
    if isinstance(value, dict):
        found = cast(dict[str, Any], value)  # json object -- isinstance narrows only to dict[Unknown]
        if isinstance(found.get("id"), str):
            into.setdefault(found["id"], []).append(json.dumps(found, sort_keys=True))
        for v in found.values():
            entries(v, into)
    elif isinstance(value, list):
        for v in cast(list[Any], value):  # json array -- isinstance narrows only to list[Unknown]
            entries(v, into)
    return into


def at(ref: str, path: str) -> dict[str, list[str]]:
    shown = git("show", f"{ref}:{path}")
    return entries(json.loads(shown.stdout), {}) if shown.returncode == 0 else {}


def changed_ids(base: str, path: str) -> set[str]:
    before, after = at(base, path), at("HEAD", path)
    return {i for i in before.keys() | after.keys() if sorted(before.get(i, [])) != sorted(after.get(i, []))}


def touched(base: str | None) -> dict[str, list[str]]:
    if not base:
        return {"paths": [], "ids": []}
    diff = git("diff", "--no-renames", "--name-only", base, "HEAD")
    if diff.returncode != 0:
        raise SystemExit(f"git diff {base} HEAD failed: {diff.stderr.strip()}")
    paths = diff.stdout.split()
    ids = set[str]().union(*(changed_ids(base, p) for p in paths if p.startswith(DATA) and p.endswith(".json")))
    return {"paths": paths, "ids": sorted(ids)}


if __name__ == "__main__":
    print(json.dumps(touched(sys.argv[1] if len(sys.argv) > 1 else None)))
