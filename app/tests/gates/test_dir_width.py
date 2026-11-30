"""No directory holds more than LIMIT tracked files directly: a directory of small files is grouped by subject into
subdirectories. Nothing is held."""
from pathlib import PurePosixPath

from tests.gates.tree import tracked

LIMIT = 20


def over(paths: list[str]) -> dict[str, int]:
    widths: dict[str, int] = {}
    for p in paths:
        d = PurePosixPath(p).parent.as_posix()
        widths[d] = widths.get(d, 0) + 1
    return {d: n for d, n in widths.items() if n > LIMIT}


def test_the_gate_sees_the_tree():
    assert "app/tests/gates/test_dir_width.py" in tracked(), "the gate would pass on nothing"


def test_no_directory_over_the_limit():
    found = over(tracked())
    assert not found, f"over {LIMIT} files in one directory (group them by subject into subdirectories): {found}"


def test_a_planted_wide_directory_is_caught():
    wide = [f"d/f{i}.py" for i in range(LIMIT + 1)]
    narrow = [f"e/f{i}.py" for i in range(LIMIT)] + [f"d/sub/f{i}.py" for i in range(LIMIT)]
    assert over(narrow) == {}
    assert over(wide + narrow) == {"d": LIMIT + 1}
