"""The `docs` job runs every test that reads a file under docs/ (.github/workflows/ci.yml), so a documentation-only pull
request cannot merge green and turn main red. A reader is found by what it opens: a path built with `/ "docs"`, a
"docs/..." string outside a docstring, or the tracked tree through tests.gates.tree, which lists docs/ with the rest."""
import ast
import re
from pathlib import Path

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
