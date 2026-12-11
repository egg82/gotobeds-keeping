"""Every citation of a doc section names a heading that exists: `docs/<path>.md, "<heading>"` anywhere in the tracked
tree resolves to a `##` or `###` heading with exactly that text in that file (in docs/systems/, a row of the
inventory tables counts), and every entry in a router (docs/decisions.md, docs/engineering.md, docs/story.md) links a
heading to the file that holds it. Only paths and quoted headings are checked, never the prose around them.

A quoted heading may wrap across lines, through comment markers; `and "<heading>"` after the first names another
section of the same file. A bare `decisions.md` (and the other top-level docs' names) means the file under docs/."""
import re
from pathlib import Path

from tests.gates.tree import ROOT, tracked

DOC = r"(?<![\w/.-])(docs/[\w/-]+\.md|(?:decisions|engineering|systems|year)(?:/[\w-]+)?\.md)"
GAP = r"\s+(?:(?:#|//|\*|--|>)\s+)?"
QUOTED = r"\\?\"((?:[^\"\\]|\\n|\\(?!\"))+?)\\?\""
# the path, an optional closing backtick, then `, "`, ` "`, ` ("` or `'s "` before the quoted heading
CITE = re.compile(DOC + r"`?(?:,(?:" + GAP + r")?|\s+\(?|'s\s+)" + QUOTED)
MORE = re.compile(GAP + "and" + GAP + QUOTED)
WRAP = re.compile(r"(?:\\n|\s)+(?:(?:#|//|\*|--|>)\s+)?")
LONGEST = 140
HEADING = re.compile(r"^#{2,3} (.+?)\s*$", re.M)
ROW = re.compile(r"^\| ([^|]+?) \|", re.M)
ROUTERS = ["docs/decisions.md", "docs/engineering.md", "docs/story.md", "docs/systems.md"]
ENTRY = re.compile(r"^- \[([^\]]+)\]\(([\w./-]+\.md)\)", re.M)
FLOOR = 150
SKIP = {".png", ".jpg", ".webp", ".ogg", ".mp3", ".woff2", ".ttf", ".ico"}


def flat(heading: str) -> str:
    return WRAP.sub(" ", heading).strip()


def citations(text: str) -> list[tuple[str, str, int]]:
    """(cited path under docs/, heading, line) for every section citation in one file's text."""
    out: list[tuple[str, str, int]] = []
    for m in CITE.finditer(text):
        path = m.group(1) if m.group(1).startswith("docs/") else "docs/" + m.group(1)
        line = text.count("\n", 0, m.start()) + 1
        names = [m.group(2)]
        end = m.end()
        while (more := MORE.match(text, end)):
            names.append(more.group(1))
            end = more.end()
        out += [(path, flat(n), line) for n in names if len(flat(n)) <= LONGEST]
    return out


def headings(path: str, text: str) -> set[str]:
    found = set(HEADING.findall(text))
    return found | set(ROW.findall(text)) if path.startswith("docs/systems/") else found


def check_citations(files: dict[str, str], docs: dict[str, str]) -> tuple[list[str], int]:
    bad: list[str] = []
    seen = 0
    known = {p: headings(p, t) for p, t in docs.items()}
    for name, text in files.items():
        for path, heading, line in citations(text):
            seen += 1
            if path not in known:
                bad.append(f"{name}:{line}: {path} does not exist")
            elif heading not in known[path]:
                bad.append(f'{name}:{line}: {path} has no heading "{heading}"')
    return bad, seen


def check_router(router: str, text: str, docs: dict[str, str]) -> tuple[list[str], int]:
    bad: list[str] = []
    entries = ENTRY.findall(text)
    for title, target in entries:
        path = (Path(router).parent / target).as_posix()
        if path not in docs:
            bad.append(f"{router}: [{title}] points at {path}, which does not exist")
        elif title not in headings(path, docs[path]):
            bad.append(f'{router}: {path} has no heading "{title}"')
    return bad, len(entries)


def tree() -> tuple[dict[str, str], dict[str, str]]:
    """The tracked text files, this one left out (its planted cases name headings that do not exist), and the docs."""
    this = Path(__file__).resolve().relative_to(ROOT).as_posix()
    files = {p: (ROOT / p).read_text(encoding="utf-8", errors="replace") for p in tracked()
             if Path(p).suffix not in SKIP and p != this}
    return files, {p: t for p, t in files.items() if p.startswith("docs/") and p.endswith(".md")}


def test_every_cited_heading_exists():
    files, docs = tree()
    bad, seen = check_citations(files, docs)
    assert not bad, "\n".join(bad)
    assert seen > FLOOR, f"found {seen} citations: the scan is blind"


def test_every_router_entry_resolves():
    _, docs = tree()
    for router in ROUTERS:
        bad, entries = check_router(router, docs[router], docs)
        assert not bad, "\n".join(bad)
        assert entries >= 4, f"{router}: found {entries} entries: the scan is blind"


def test_a_planted_bad_heading_and_bad_path_are_caught():
    docs = {"docs/a.md": "# A\n\n## Time is spent, never raced\n\nbody\n", "docs/systems/engine.md": "| Costs | x |\n"}
    good = ('# docs/a.md, "Time is spent,\n# never raced" and "Time is spent, never raced"\n'
            '`docs/systems/engine.md`, "Costs"; (docs/a.md,\n// \\"Time is\\nspent, never raced\\")')
    assert check_citations({"f.py": good}, docs) == ([], 4)
    planted = {"f.py": 'docs/a.md, "Time is spent"\n', "g.ts": '// docs/decisions/gone.md, "Time is spent, never raced"'}
    bad, seen = check_citations(planted, docs)
    assert seen == 2 and len(bad) == 2 and "no heading" in bad[0] and "does not exist" in bad[1]


def test_a_planted_bad_router_entry_is_caught():
    docs = {"docs/r.md": "", "docs/r/a.md": "## One action, one word, one place\n"}
    ok = "## Area: [r/a.md](r/a.md)\n\n- [One action, one word, one place](r/a.md): a line\n"
    assert check_router("docs/r.md", ok, docs) == ([], 1)
    for planted in ["- [One action](r/a.md): x\n", "- [One action, one word, one place](r/b.md): x\n"]:
        assert len(check_router("docs/r.md", planted, docs)[0]) == 1
