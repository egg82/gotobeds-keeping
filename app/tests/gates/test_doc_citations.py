"""Every backticked path in docs/systems.md and its area files, the three routers, the decision area files and the
engineering files exists, so the docs cannot describe code that is gone. Only code-shaped tokens are checked, never
the prose around them.

A reference to something not built yet is followed directly by `<!--planned-->`: it is skipped while its target is
missing and fails once the target exists (remove the marker then). A reference into another repository is followed by
`<!--external-->` and never checked. Do not drop the backticks to get past this test."""
import fnmatch
import functools
import os
import re
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASES = [ROOT, ROOT / "docs", ROOT / "app", ROOT / "app" / "gotobeds_app"]
SKIP_DIRS = {"node_modules", ".git", "build", ".venv"}
PATH = re.compile(r"^[~\w./*-]+\.(?:py|ts|mjs|md|txt|json|toml|ya?ml|sh|sql|html)$|^[\w.-]+(?:/[\w.-]+)+/$")
TOKEN = re.compile(r"`([^`\n]+)`(<!--(planned|external)-->)?")
# (document, floor on paths found)
DOCS = [("docs/systems.md", 1),
        *[(f"docs/systems/{p.name}", 10) for p in sorted((ROOT / "docs" / "systems").glob("*.md"))],
        ("docs/decisions.md", 1), ("docs/engineering.md", 1), ("docs/story.md", 1),
        ("docs/engineering/shipping.md", 5), ("docs/engineering/writing-code.md", 5),
        ("docs/engineering/simulator.md", 10), ("docs/engineering/saves.md", 10),
        *[(f"docs/decisions/{p.name}", 1) for p in sorted((ROOT / "docs" / "decisions").glob("*.md"))]]


@functools.cache
def names_in_tree() -> frozenset[str]:
    """Every file and directory name under the root, with SKIP_DIRS never entered."""
    names: set[str] = set()
    for _, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        names.update(dirnames, filenames)
    return frozenset(names)


def path_exists(token: str) -> bool:
    """Resolves against the repo root, docs, app or the package; a bare file name is looked for anywhere."""
    if token.startswith("~"):
        return True  # outside this repo
    if "/" in token:
        return any(list(b.glob(token.rstrip("/"))) for b in BASES)
    return any(fnmatch.fnmatchcase(n, token) for n in names_in_tree())


def check(text: str, exists: Callable[[str], bool]) -> tuple[list[str], int]:
    """Problems in one document's text, and how many paths it checked."""
    bad: list[str] = []
    paths = 0
    for m in TOKEN.finditer(text):
        token, marker = m.group(1).split()[0] if m.group(1).strip() else "", m.group(3)
        if marker == "external" or not PATH.match(token):
            continue
        paths += 1
        ok = exists(token)
        if marker == "planned" and ok:
            bad.append(f"`{token}` is marked planned but exists now: remove the marker")
        elif marker != "planned" and not ok:
            bad.append(f"`{token}` does not resolve (mark it <!--planned--> if it is not built yet)")
    return bad, paths


def test_the_citations_resolve():
    for doc, floor in DOCS:
        bad, paths = check((ROOT / doc).read_text(), path_exists)
        assert not bad, f"{doc}:\n" + "\n".join(bad)
        assert paths >= floor, f"{doc}: found {paths} paths: the scan is blind"


def test_the_checker_can_fail():
    def exists(token: str) -> bool:
        return token == "a/b.py"

    assert check("`a/b.py` and `plain` words", exists) == ([], 1)
    assert len(check("`gone/x.py`", exists)[0]) == 1
    assert check("`gone/x.py`<!--planned-->", exists)[0] == []
    assert len(check("`a/b.py`<!--planned-->", exists)[0]) == 1
    assert check("`gone/x.py`<!--external-->", exists) == ([], 0)
    assert check("`gotobeds.yggdrasil.pub`", exists) == ([], 0)


def test_the_real_resolver_can_fail():
    assert path_exists("docs/systems.md") and path_exists("decisions.md") and path_exists("gotobeds_app/logs.py")
    assert not path_exists("docs/no-such-file.md") and not path_exists("no_such_file.py")
