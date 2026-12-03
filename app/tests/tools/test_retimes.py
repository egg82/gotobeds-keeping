"""tools/retimes.py over fake `retimes` artifact directories: three nights trigger, two do not, a night counts a test once,
and a night with no artifact counts as no retime and is said."""
from pathlib import Path

import pytest
import retimes

TEST = "tests/api/test_slow.py::test_walk"


def line(test: str = TEST, first: float = 4.5, second: float = 3.9) -> str:
    return (f"ts=2026-12-01T03:20:00.000Z level=info logger=gotobeds.tests event=test.retimed test={test} "
            f"first_s={first} second_s={second} ceiling_s=4.0 passed=true")


def night(root: Path, name: str, *lines: str) -> Path:
    path = root / name
    path.mkdir()
    (path / "retimes-rest.log").write_text("\n".join(lines) + "\n")
    return path


def run(dirs: list[Path], threshold: int = 3) -> tuple[list[str], list[str]]:
    return retimes.report({d.name: retimes.read_night(d) for d in dirs}, threshold)


def test_three_nights_trigger_and_the_line_names_the_test_with_its_timings(tmp_path: Path):
    nights = [night(tmp_path, f"n{i}", line(second=3.5 + i / 10)) for i in range(3)]
    notes, hits = run(nights)
    assert notes == [] and len(hits) == 1
    assert TEST in hits[0] and "3 of 3 nights" in hits[0] and "n2 4.50s then 3.70s" in hits[0]


def test_two_nights_do_not_trigger(tmp_path: Path):
    nights = [night(tmp_path, "n0", line()), night(tmp_path, "n1", line()), night(tmp_path, "n2", line("tests/x.py::test_y"))]
    assert run(nights)[1] == []


def test_a_test_retimed_three_times_in_one_night_counts_once(tmp_path: Path):
    nights = [night(tmp_path, "n0", line(), line(), line()), night(tmp_path, "n1", line()), night(tmp_path, "n2")]
    assert run(nights)[1] == []


def test_a_missing_night_counts_as_no_retime_and_is_said(tmp_path: Path):
    nights = [night(tmp_path, "n0", line()), night(tmp_path, "n1", line()), tmp_path / "n2", night(tmp_path, "n3", line())]
    (tmp_path / "empty").mkdir()
    notes, hits = run([*nights, tmp_path / "empty"])
    assert len(hits) == 1 and "3 of 5 nights" in hits[0]
    assert sorted(notes) == ["no retimes artifact for empty: counted as no retime",
                             "no retimes artifact for n2: counted as no retime"]
    assert run(nights[:3])[1] == []  # the same two retimes plus a missing night: no trigger


def test_other_lines_and_a_quoted_test_id_are_read_correctly(tmp_path: Path):
    spaced = 'tests/a.py::test_b[two words]'
    nights = [night(tmp_path, f"n{i}", "ts=x level=info event=other test=nope", line(f'"{spaced}"')) for i in range(3)]
    assert spaced in run(nights)[1][0]


def test_main_exits_one_on_a_trigger_and_zero_without(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    nights = [night(tmp_path, f"n{i}", line()) for i in range(3)]
    assert retimes.main([str(n) for n in nights]) == 1
    assert TEST in capsys.readouterr().out
    assert retimes.main([str(n) for n in nights[:2]]) == 0
