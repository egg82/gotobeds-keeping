"""A suppression removes an error the way a fix does, so each one names its rule and carries a reason on the same line
after ` -- `: `# pyright: ignore[reportFoo] -- stubs are partial`, `# noqa: E402 -- sys.path is set above`. Counted:
`# pyright: ignore`, `# type: ignore`, `# noqa` and `cast(` in Python; `@ts-ignore`, `@ts-expect-error` and
`as unknown as` in TypeScript (a cast names no rule, so it needs only the reason). Nothing is held.

One that covers a whole file fails with any reason: a `# pyright:` setting other than `strict`, a `# type: ignore` above
the first line of code, and `// @ts-nocheck`."""
import ast
import io
import re
import tokenize

from tests.gates.tree import ROOT, source

REASON = re.compile(r"\s--\s+\S.{2,}")
PYRIGHT_FILE = re.compile(r"#\s*pyright:(?!\s*(ignore|strict\s*$))")
TYPE_IGNORE = re.compile(r"#\s*type:\s*ignore(\[[^\]]+\])?")
PY_COMMENT = [
    ("pyright-ignore", re.compile(r"#\s*pyright:\s*ignore(\[[^\]]+\])?")),
    ("type-ignore", TYPE_IGNORE),
    ("noqa", re.compile(r"#\s*noqa(:\s*[A-Z]+\d+)?")),
]
TS_NOCHECK = re.compile(r"^\s*//+\s*@ts-nocheck")
TS_LINE = [
    ("ts-ignore", re.compile(r"@ts-ignore")),
    ("ts-expect-error", re.compile(r"@ts-expect-error")),
    ("as-unknown-as", re.compile(r"\bas unknown as\b")),
]


def py_suppressions(text: str) -> list[tuple[str, bool]]:
    """(kind, explained) per suppression: comments by the tokenizer and `cast(` calls by the parser, so a string that
    mentions one is not counted."""
    out: list[tuple[str, bool]] = []
    if not any(word in text for word in ("ignore", "noqa", "cast", "pyright")):
        return out  # none of them can be spelled without one of these
    lines = text.splitlines()
    before_code = True
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            if PYRIGHT_FILE.match(tok.string):
                out.append(("pyright-file", False))
            elif before_code and TYPE_IGNORE.search(tok.string):
                out.append(("type-ignore-file", False))
                continue
            for kind, pat in PY_COMMENT:
                if m := pat.search(tok.string):
                    out.append((kind, bool(m.group(1)) and bool(REASON.search(lines[tok.start[0] - 1]))))
        elif tok.type not in (tokenize.NL, tokenize.NEWLINE):
            before_code = False
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call):
            f = node.func
            if (isinstance(f, ast.Name) and f.id == "cast") or (isinstance(f, ast.Attribute) and f.attr == "cast"):
                out.append(("cast", bool(REASON.search(lines[node.lineno - 1]))))
    return out


def ts_suppressions(text: str) -> list[tuple[str, bool]]:
    lines = text.splitlines()
    return ([("ts-nocheck", False) for line in lines if TS_NOCHECK.search(line)]
            + [(kind, bool(REASON.search(line))) for line in lines for kind, pat in TS_LINE if pat.search(line)])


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
    assert not bad, "a suppression without its rule and ` -- reason`, or over a whole file (fix the cause, or explain it on its line):\n" + "\n".join(bad)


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


def test_a_suppression_that_covers_a_whole_file_fails_whatever_it_says():
    for head in ("# pyright: basic\n", "#pyright:basic\n", "# pyright: reportAttributeAccessIssue=false\n",
                 "# type: ignore\n", "# stubs  # type: ignore[x] -- why\n", "#!/usr/bin/env python\n\n# type: ignore[x] -- why\n"):
        assert [ok for _, ok in py_suppressions(head + "x = 1\n")] == [False], head
    assert py_suppressions("x = 1  # pyright: basic -- why\n") == [("pyright-file", False)]
    assert py_suppressions("# pyright: strict\nx = 1\n") == []
    assert py_suppressions("import y\n# type: ignore[x] -- this line only\n") == [("type-ignore", True)]
    for head in ("// @ts-nocheck\n", "//@ts-nocheck -- why\n", "/// @ts-nocheck\n"):
        assert ts_suppressions(head) == [("ts-nocheck", False)], head
    assert ts_suppressions("// tsc honours @ts-nocheck only at the start of a comment\n") == []
