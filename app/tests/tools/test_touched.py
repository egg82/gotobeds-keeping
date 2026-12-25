"""tools/touched.py: every changed path, and the ids of the JSON entries under app/gotobeds_app/ that differ, added and
removed ones included, nested ones too; nothing for no base."""
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

import touched

DATA = Path("app/gotobeds_app/content/data")


def commit(repo: Path, files: dict[str, object]) -> str:
    for name, value in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"], cwd=repo, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_the_changed_paths_and_the_ids_of_entries_that_differ(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    visits: Any = {"visits": [{"id": "kept", "day": 1}, {"id": "moved", "day": 2, "options": [{"id": "opt", "text": "a"}]},
                         {"id": "gone", "day": 3}]}
    base = commit(tmp_path, {str(DATA / "visits.json"): visits, "notes/a.md": "x", "tools/x.json": {"id": "outside"}})
    visits["visits"][1]["options"][0]["text"] = "b"
    visits["visits"] = [*visits["visits"][:2], {"id": "new", "day": 4}]
    commit(tmp_path, {str(DATA / "visits.json"): visits, "notes/a.md": "y", "tools/x.json": {"id": "outside", "n": 1}})
    monkeypatch.chdir(tmp_path)
    found = touched.touched(base)
    assert sorted(found["paths"]) == ["app/gotobeds_app/content/data/visits.json", "notes/a.md", "tools/x.json"]
    assert found["ids"] == ["gone", "moved", "new", "opt"]
    assert touched.touched(None) == {"paths": [], "ids": []}


def test_a_moved_file_counts_at_both_its_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    base = commit(tmp_path, {str(DATA / "visits.json"): {"visits": [{"id": "kept", "day": 1}]}})
    (tmp_path / "notes").mkdir()
    (tmp_path / DATA / "visits.json").rename(tmp_path / "notes" / "visits.json")
    commit(tmp_path, {})
    monkeypatch.chdir(tmp_path)
    found = touched.touched(base)
    assert sorted(found["paths"]) == ["app/gotobeds_app/content/data/visits.json", "notes/visits.json"]
    assert found["ids"] == ["kept"]


def test_a_base_git_cannot_read_fails_loudly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    commit(tmp_path, {"a.txt": "x"})
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="git diff"):
        touched.touched("0" * 40)
