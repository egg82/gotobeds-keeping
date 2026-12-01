"""docs/year.md and the shipped `days.json` agree: every visit placed in `days.json` has a row in the year's table on
the day it resolves to, and every beat id a row names in backticks is placed on that row's day."""
import re
from pathlib import Path

from gotobeds_app.services import shipped as shipped_library

YEAR = Path(__file__).resolve().parents[3] / "docs" / "year.md"
ROW = re.compile(r"^\| (\d+) \|[^|]*\|([^|]*)\|", re.MULTILINE)
ID = re.compile(r"`([^`\n]+)`")


def rows(text: str) -> list[tuple[int, str]]:
    """Each table row's day and the beat ids its beat cell names in backticks."""
    return [(int(m.group(1)), i) for m in ROW.finditer(text) for i in ID.findall(m.group(2))]


def problems(text: str, placed: dict[str, int], visits: set[str]) -> list[str]:
    named = rows(text)
    out = [f"`{b}` is on day {d} in docs/year.md but {'not placed' if b not in placed else f'on day {placed[b]}'}"
           for d, b in named if placed.get(b) != d]
    listed = {b for _, b in named}
    out += [f"`{v}` is placed on day {placed[v]} but has no row in docs/year.md" for v in sorted(visits - listed)]
    return out


def shipped() -> tuple[dict[str, int], set[str]]:
    content = shipped_library().content
    placed = {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}
    return placed, {v.id for v in content.visits} & set(placed)


def test_the_year_table_matches_days_json() -> None:
    placed, visits = shipped()
    assert len(rows(YEAR.read_text())) >= len(visits) > 0, "the scan found no rows: the table's shape changed"
    assert problems(YEAR.read_text(), placed, visits) == []


def test_the_check_can_fail() -> None:
    placed, visits = {"a": 3, "b": 5}, {"a", "b"}
    table = "| Day | Date | Beat |\n|---|---|---|\n| 3 | Mon | `a` |\n| 5 | Wed | `b` and plain words |\n"
    assert rows(table) == [(3, "a"), (5, "b")] and problems(table, placed, visits) == []
    assert len(problems(table.replace("| 5 |", "| 6 |"), placed, visits)) == 1
    assert len(problems(table.replace("`b`", "b"), placed, visits)) == 1
    assert len(problems(table + "| 7 | Fri | `typo` |\n", placed, visits)) == 1
