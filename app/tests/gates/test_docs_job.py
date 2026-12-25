"""The `docs` job runs every test that reads a file under docs/ (.github/workflows/ci.yml), so a documentation-only pull
request cannot merge green and turn main red. A reader is found by what it opens: a path built with `/ "docs"`, a
"docs/..." string outside a docstring, or the tracked tree through tests.gates.tree, which lists docs/ with the rest.

What counts as documentation-only is `changes`' own shell, run here over a throwaway repository."""
import ast
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

TESTS = Path(__file__).resolve().parents[1]
CI = TESTS.parents[1] / ".github" / "workflows" / "ci.yml"


def reads_docs(source: str) -> bool:
    if "docs" not in source and "tests.gates.tree" not in source:
        return False
    tree = ast.parse(source)
    if any(isinstance(n, ast.ImportFrom) and n.module == "tests.gates.tree" for n in ast.walk(tree)):
        return True
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    joined = {id(s) for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) for s in (n.left, n.right)}
    return any(isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings
               and (n.value.startswith("docs/") or (n.value == "docs" and id(n) in joined)) for n in ast.walk(tree))


def docs_job_tests() -> set[str]:
    steps = yaml.safe_load(CI.read_text())["jobs"]["docs"]["steps"]
    return {t for s in steps for t in re.findall(r"tests/\S+\.py", s.get("run", ""))}


def test_the_docs_job_runs_every_test_that_reads_a_doc():
    readers = {p.relative_to(TESTS.parent).as_posix() for p in TESTS.rglob("test_*.py") if reads_docs(p.read_text())}
    assert "tests/content/test_year_plan.py" in readers, "the scan found no reader it knows of"
    assert "tests/gates/test_dir_width.py" in readers, "the scan found no tree reader it knows of"
    assert readers <= docs_job_tests(), f"add to the docs job: {sorted(readers - docs_job_tests())}"


def test_a_docs_reader_is_found_by_its_path_and_not_by_its_docstring():
    assert reads_docs('from pathlib import Path\nP = Path(__file__).parents[3] / "docs" / "year.md"\n')
    assert reads_docs('open("docs/year.md")\n')
    assert not reads_docs('"""Reads docs/year.md."""\nJOBS = {"docs"}\n')


def test_a_test_that_reads_the_tracked_tree_is_a_docs_reader():
    assert reads_docs('from tests.gates.tree import tracked\n\ndef test_x():\n    assert tracked()\n')
    assert not reads_docs('from tests.gates.test_dir_width import LIMIT\n')


def plays_code(repo: Path, *change: str) -> bool:
    """What `changes` answers for a pull request that makes one `git <change>` to a repository holding one code file."""
    def git(*args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, check=True, capture_output=True)
    repo.mkdir()
    (repo / "docs").mkdir()
    (repo / "app.py").write_text("x = 1\n")
    (repo / "docs" / "a.md").write_text("a\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git(*change)
    git("commit", "-qm", "change")
    step = next(s for s in yaml.safe_load(CI.read_text())["jobs"]["changes"]["steps"] if s.get("id") == "diff")
    env = {**os.environ, "EVENT": "pull_request", "BASE_REF": "main", "RUNNER_TEMP": str(repo.parent),
           "GITHUB_OUTPUT": str(repo.parent / "output")}
    subprocess.run(["bash", "-e", "-c", step["run"]], cwd=repo, env=env, check=True, capture_output=True)
    return "code=true" in (repo.parent / "output").read_text().splitlines()


@pytest.mark.parametrize(("change", "code"), [
    (("mv", "app.py", "docs/app.py"), True),  # the file left the code: a rename shows its new path alone
    (("rm", "-q", "app.py"), True),
    (("rm", "-q", "docs/a.md"), False),
])
def test_code_that_leaves_for_docs_is_not_a_docs_only_change(tmp_path: Path, change: tuple[str, ...], code: bool):
    assert plays_code(tmp_path / "repo", *change) is code
