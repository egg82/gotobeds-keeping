"""The `docs` job runs every test that reads a file under docs/ (.github/workflows/ci.yml), so a documentation-only pull
request cannot merge green and turn main red. A reader is found by what it opens: a path built with `/ "docs"` or a
"docs/..." string outside a docstring."""
import ast
import re
from pathlib import Path

import pytest
import yaml

TESTS = Path(__file__).resolve().parents[1]
CI = TESTS.parents[1] / ".github" / "workflows" / "ci.yml"


def reads_docs(source: str) -> bool:
    tree = ast.parse(source)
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
    texts = {p: p.read_text() for p in TESTS.rglob("test_*.py")}
    readers = {p.relative_to(TESTS.parent).as_posix() for p, text in texts.items() if "docs" in text and reads_docs(text)}
    assert "tests/content/test_year_plan.py" in readers, "the scan found no reader it knows of"
    assert readers <= docs_job_tests(), f"add to the docs job: {sorted(readers - docs_job_tests())}"


def test_a_docs_reader_is_found_by_its_path_and_not_by_its_docstring():
    assert reads_docs('from pathlib import Path\nP = Path(__file__).parents[3] / "docs" / "year.md"\n')
    assert reads_docs('open("docs/year.md")\n')
    assert not reads_docs('"""Reads docs/year.md."""\nJOBS = {"docs"}\n')


@pytest.mark.xfail(strict=True, reason="a test that reads the whole tracked tree is not yet counted as a docs reader")
def test_a_test_that_reads_the_tracked_tree_is_a_docs_reader():
    assert reads_docs('from tests.gates.tree import tracked\n\ndef test_x():\n    assert tracked()\n')
    readers = {p.relative_to(TESTS.parent).as_posix() for p in TESTS.rglob("test_*.py") if reads_docs(p.read_text())}
    assert "tests/gates/test_household_names.py" in readers
    assert readers <= docs_job_tests(), f"add to the docs job: {sorted(readers - docs_job_tests())}"
