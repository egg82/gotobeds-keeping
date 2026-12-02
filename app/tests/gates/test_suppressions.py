"""A suppression removes an error the way a fix does, so each one names its rule and carries a reason on the same line
after ` -- `: `# pyright: ignore[reportFoo] -- stubs are partial`, `# noqa: E402 -- sys.path is set above`. Counted:
`# pyright: ignore`, `# type: ignore`, `# noqa` and `cast(` in Python; `@ts-ignore`, `@ts-expect-error` and
`as unknown as` in TypeScript (a cast names no rule, so it needs only the reason). Nothing is held."""
import ast
import io
import re
import tokenize

from tests.gates.tree import ROOT, source

REASON = re.compile(r"\s--\s+\S.{2,}")
PY_COMMENT = [
    ("pyright-ignore", re.compile(r"#\s*pyright:\s*ignore(\[[^\]]+\])?")),
    ("type-ignore", re.compile(r"#\s*type:\s*ignore(\[[^\]]+\])?")),
    ("noqa", re.compile(r"#\s*noqa(:\s*[A-Z]+\d+)?")),
]
TS_LINE = [
    ("ts-ignore", re.compile(r"@ts-ignore")),
    ("ts-expect-error", re.compile(r"@ts-expect-error")),
    ("as-unknown-as", re.compile(r"\bas unknown as\b")),
]


def py_suppressions(text: str) -> list[tuple[str, bool]]:
    """(kind, explained) per suppression: comments by the tokenizer and `cast(` calls by the parser, so a string that
    mentions one is not counted."""
    out: list[tuple[str, bool]] = []
    if not any(word in text for word in ("ignore", "noqa", "cast")):
        return out  # none of the four can be spelled without one of these
    lines = text.splitlines()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            for kind, pat in PY_COMMENT:
                if m := pat.search(tok.string):
                    out.append((kind, bool(m.group(1)) and bool(REASON.search(lines[tok.start[0] - 1]))))
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call):
            f = node.func
            if (isinstance(f, ast.Name) and f.id == "cast") or (isinstance(f, ast.Attribute) and f.attr == "cast"):
                out.append(("cast", bool(REASON.search(lines[node.lineno - 1]))))
    return out


def ts_suppressions(text: str) -> list[tuple[str, bool]]:
    return [(kind, bool(REASON.search(line))) for line in text.splitlines() for kind, pat in TS_LINE if pat.search(line)]


def unexplained() -> list[str]:
    bad: list[str] = []
    for p in source():
        text = (ROOT / p).read_text(encoding="utf-8")
        found = py_suppressions(text) if p.endswith(".py") else ts_suppressions(text)
        bad += [f"{p}: {kind}" for kind, ok in found if not ok]
    return bad


def test_the_gate_sees_the_code():
    assert any(p.endswith(".py") for p in source()), "the gate would pass on nothing"


def test_every_suppression_names_its_rule_and_reason():
    bad = unexplained()
    assert not bad, "a suppression without its rule and ` -- reason` (fix the cause, or explain it):\n" + "\n".join(bad)


def test_planted_suppressions_are_found_and_explained_ones_told_apart():
    py = (
        "import typing\n"
        "a = typing.cast(int, 1)\n"
        "b = cast(int, 1)  # sound -- json narrowed above\n"
        "c = f(x)  # pyright: ignore[reportFoo] -- stubs are partial\n"
        "d = f(x)  # pyright: ignore\n"
        "e = f(x)  # type: ignore[arg-type]\n"
        "from y import z  # noqa: E402 -- path set above\n"
        "from y import w  # noqa\n"
        's = "# noqa and cast(int, 1) in a string"\n'
    )
    assert py_suppressions(py) == [
        ("pyright-ignore", True), ("pyright-ignore", False), ("type-ignore", False),
        ("noqa", True), ("noqa", False), ("cast", False), ("cast", True),
    ]
    ts = "const a = x as unknown as Y;\nconst b = x as unknown as Y; // fake node -- the test double\n// @ts-ignore\n"
    assert ts_suppressions(ts) == [("as-unknown-as", False), ("as-unknown-as", True), ("ts-ignore", False)]
