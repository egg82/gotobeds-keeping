"""Which tests keep passing only on their retime (docs/engineering/writing-code.md, "Structural gates", per-test time).

    python tools/retimes.py [--threshold 3] NIGHT_DIR...

Each NIGHT_DIR is the `retimes` artifact one nightly run uploaded: files of `test.retimed` lines (app/tests/time_gate.py)
from every shard. A directory that is missing or holds no files is a night with no artifact: it counts as no retime and
is said. A test is counted once per night however often it was retimed in it. Prints one line per test retimed on THRESHOLD
nights or more, with its timings, and exits 1 if there is any; the notes about missing nights print either way."""
import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

FIELD = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|\S*)')
Night = dict[str, tuple[float, float]]


def retimed(line: str) -> tuple[str, float, float] | None:
    """The test and its two timings from a `test.retimed` line; None for any other line."""
    fields = {k: v.strip('"') for k, v in FIELD.findall(line)}
    if fields.get("event") != "test.retimed":
        return None
    return fields["test"], float(fields["first_s"]), float(fields["second_s"])


def read_night(path: Path) -> Night | None:
    """Per test, its slowest retime of the night; None when the night has no artifact files."""
    files = sorted(f for f in path.rglob("*") if f.is_file()) if path.is_dir() else []
    if not files:
        return None
    night: Night = {}
    for file in files:
        for line in file.read_text().splitlines():
            found = retimed(line)
            if found and (found[0] not in night or found[2] > night[found[0]][1]):
                night[found[0]] = (found[1], found[2])
    return night


def report(nights: dict[str, Night | None], threshold: int) -> tuple[list[str], list[str]]:
    """(notes about missing nights, a line per test retimed on `threshold` nights or more)."""
    notes = [f"no retimes artifact for {name}: counted as no retime" for name, night in nights.items() if night is None]
    seen: dict[str, list[str]] = {}
    for name, night in nights.items():
        for test, (first, second) in (night or {}).items():
            seen.setdefault(test, []).append(f"{name} {first:.2f}s then {second:.2f}s")
    hits = [f"{test}: retimed on {len(each)} of {len(nights)} nights ({'; '.join(each)})"
            for test, each in sorted(seen.items()) if len(each) >= threshold]
    return notes, hits


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--threshold", type=int, default=3)
    parser.add_argument("nights", nargs="+", type=Path)
    args = parser.parse_args(argv)
    notes, hits = report({d.name: read_night(d) for d in args.nights}, args.threshold)
    print("\n".join(notes + hits))
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
