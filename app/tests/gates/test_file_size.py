"""No tracked source file (Python, TypeScript, build scripts, tests included) grows past LIMIT lines: a file is a group
of functions with one purpose. Nothing is held: a long file is split, never let through."""
from pathlib import Path

from tests.gates.tree import ROOT, source

LIMIT = 300


def over(paths: list[str], root: Path = ROOT) -> dict[str, int]:
    out: dict[str, int] = {}
    for p in paths:
        n = len((root / p).read_text(encoding="utf-8", errors="replace").splitlines())
        if n > LIMIT:
            out[p] = n
    return out


def test_the_gate_sees_the_code():
    paths = source()
    assert "app/tests/gates/test_file_size.py" in paths and len(paths) >= 5, "the gate would pass on (nearly) nothing"


def test_no_file_over_the_limit():
    found = over(source())
    assert not found, f"over {LIMIT} lines (split it): {found}"


def test_a_planted_long_file_is_caught(tmp_path: Path):
    (tmp_path / "long.py").write_text("x = 1\n" * (LIMIT + 1))
    (tmp_path / "short.py").write_text("x = 1\n" * LIMIT)
    assert over(["long.py", "short.py"], tmp_path) == {"long.py": LIMIT + 1}
