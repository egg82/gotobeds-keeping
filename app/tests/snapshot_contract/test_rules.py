"""Snapshot contract: the digest a snapshot is made and read under changes with anything replay reads and with nothing else
(saves/rules.py: `digest_of`, `rules_digest`)."""
from pathlib import Path

import pytest

from gotobeds_app.saves import rules


def tree(root: Path) -> Path:
    (root / "engine").mkdir(parents=True)
    (root / "engine" / "play.py").write_text("one")
    (root / "content.json").write_text("{}")
    return root


def test_the_digest_is_the_same_for_the_same_files_wherever_the_tree_lives(tmp_path: Path):
    assert rules.digest_of(tree(tmp_path / "a")) == rules.digest_of(tree(tmp_path / "b"))


@pytest.mark.parametrize("change", ["edit py", "edit json", "rename", "add py", "add json", "add nested", "move into folder"])
def test_a_change_to_what_replay_reads_changes_the_digest(tmp_path: Path, change: str):
    root = tree(tmp_path / "a")
    before = rules.digest_of(root)
    match change:
        case "edit py":
            (root / "engine" / "play.py").write_text("two")
        case "edit json":
            (root / "content.json").write_text("[]")
        case "rename":
            (root / "engine" / "play.py").rename(root / "engine" / "apply.py")
        case "add py":
            (root / "extra.py").write_text("")
        case "add json":
            (root / "extra.json").write_text("{}")
        case "add nested":
            (root / "engine" / "deep").mkdir()
            (root / "engine" / "deep" / "x.py").write_text("")
        case "move into folder":
            (root / "content.json").rename(root / "engine" / "content.json")
        case _:
            raise AssertionError(change)
    assert rules.digest_of(root) != before


@pytest.mark.parametrize("where", ["static/page.py", "build/bundle.json", "__pycache__/play.py", "engine/__pycache__/play.json",
                                   "notes.txt", "engine/readme.md", "image.png"])
def test_a_file_replay_does_not_read_leaves_the_digest_alone(tmp_path: Path, where: str):
    root = tree(tmp_path / "a")
    before = rules.digest_of(root)
    (root / where).parent.mkdir(parents=True, exist_ok=True)
    (root / where).write_text("anything")
    assert rules.digest_of(root) == before
    (root / where).write_text("something else")
    assert rules.digest_of(root) == before


def test_the_builds_digest_is_that_of_its_own_package_and_stays_put():
    assert rules.rules_digest() == rules.digest_of(rules.PACKAGE)
    assert rules.rules_digest() == rules.rules_digest()
