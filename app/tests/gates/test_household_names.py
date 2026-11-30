"""No tracked file names the household that runs the game: its people, pets, network, towns or hosts. The names are
never in the tree, in any form: CI supplies them in `GOTOBEDS_HOUSEHOLD_NAMES` (one per line or comma-separated, a
CI secret), and without it the scan skips. Every word, every dotted or hyphenated compound (`host.example.home`,
`10.0.0.1`), every dotted suffix of a host name (`a.example.home` is also looked up as `example.home`, so one held
domain covers its hosts while a public domain sharing a word passes) and every pair of adjacent words of each tracked
text file is looked up, lower-cased. The output gives paths and counts, never the names."""
import os
import re
from collections import Counter
from collections.abc import Iterable

import pytest

from tests.gates.tree import ROOT, tracked

CANARY = "zq-household-canary"  # always held, and written once in this file, so the scan is proven to find a name
THIS = "app/tests/gates/test_household_names.py"
VARIABLE = "GOTOBEDS_HOUSEHOLD_NAMES"
COMPOUND = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)+")
WORD = re.compile(r"[a-z0-9]+")


def held() -> frozenset[str]:
    given = re.split(r"[\n,]", os.environ.get(VARIABLE, ""))
    return frozenset({n.strip().lower() for n in given if n.strip()} | {CANARY})


def tokens(text: str) -> Iterable[str]:
    lowered = text.lower()
    words = WORD.findall(lowered)
    yield from words
    for compound in COMPOUND.findall(lowered):
        yield compound
        parts = compound.split(".")
        if not parts[-1].isdigit():
            yield from (".".join(parts[i:]) for i in range(1, len(parts) - 1))
    yield from (f"{a} {b}" for a, b in zip(words, words[1:]))


def hits(text: str, names: frozenset[str]) -> int:
    return sum(1 for t in tokens(text) if t in names)


@pytest.fixture(scope="module")
def found() -> tuple[int, Counter[str]]:
    names = held()
    if names == frozenset({CANARY}):
        pytest.skip(f"{VARIABLE} is unset: CI supplies the household's names as a secret")
    counts: Counter[str] = Counter()
    scanned = 0
    for path in tracked():
        try:
            text = (ROOT / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanned += 1
        if n := hits(text, names):
            counts[path] = n
    return scanned, counts


def test_no_file_names_the_household(found: tuple[int, Counter[str]]) -> None:
    scanned, counts = found
    assert scanned >= 10, f"scanned only {scanned} files"
    assert counts[THIS] == 1, "the canary in this file was not found: the scan is blind"
    over = sorted(p for p in counts if p != THIS)
    assert not over, f"a household name (people, pet, network, town, host) in: {over}; reword it"


def test_the_scan_finds_a_held_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(VARIABLE, "Robin Doe, ws-robin01\nexample.home")
    names = held()
    assert names == frozenset({"robin doe", "ws-robin01", "example.home", CANARY})
    assert hits("see Robin Doe on ws-robin01 at example.home", names) == 3
    assert hits("a household of Toby and Sam at ha.test", names) == 0
    assert hits("the nas at nas01.example.home, the site at example.pub", names) == 1
