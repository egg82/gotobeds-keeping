"""No Python function grows past LIMIT lines, tests and tools included: large functions are where bugs hide. Nothing
is held. The client's TypeScript has its own gate beside its build (docs/engineering/writing-code.md, "Structural
gates")."""
import ast
from collections.abc import Iterator

from tests.gates.tree import ROOT, source

LIMIT = 80


def functions(node: ast.AST) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Each function defined in `node`, nested ones included. A `def` is a statement, so only statement lists are
    descended into (the bodies of a block, an `else`, a `finally`, a handler, a `match` case), not the expressions in them."""
    for field in ("body", "orelse", "finalbody", "handlers", "cases"):
        for child in getattr(node, field, ()):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                yield child
            yield from functions(child)


def over(text: str, name: str) -> list[str]:
    if text.count("\n") < LIMIT:
        return []  # a file this short holds no function that long
    return [f"{name}:{n.name}" for n in functions(ast.parse(text)) if (n.end_lineno or n.lineno) - n.lineno + 1 > LIMIT]


def python() -> list[str]:
    return [p for p in source() if p.endswith(".py")]


def test_the_gate_sees_the_code():
    assert "app/gotobeds_app/logs.py" in python(), "the gate would pass on nothing"


def test_no_function_over_the_limit():
    found = [f for p in python() for f in over((ROOT / p).read_text(encoding="utf-8"), p)]
    assert not found, f"over {LIMIT} lines (split it): {found}"


def test_a_planted_long_function_is_caught():
    body = "".join(f"    x{i} = {i}\n" for i in range(LIMIT))
    assert over(f"def long():\n{body}", "p.py") == ["p.py:long"]
    assert over(f"async def nested():\n    def inner():\n{body.replace('    ', '        ')}", "p.py") == [
        "p.py:nested", "p.py:inner",
    ]
    assert over("def short():\n" + "".join(f"    x{i} = {i}\n" for i in range(LIMIT - 1)), "p.py") == []


def test_a_function_in_every_kind_of_block_is_found():
    """The walk reaches a `def` in each block a statement can sit in, and skips none that `ast.walk` finds."""
    src = (
        "if a:\n    def i(): pass\nelse:\n    def e(): pass\n"
        "for x in y:\n    def f(): pass\nwhile z:\n    def w(): pass\n"
        "with c:\n    def h(): pass\n"
        "try:\n    def t(): pass\nexcept E:\n    def x(): pass\nelse:\n    def o(): pass\nfinally:\n    def fin(): pass\n"
        "match v:\n    case 1:\n        def m(): pass\n"
        "class K:\n    def meth(self):\n        def inner(): pass\n"
    )
    walked = {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert {n.name for n in functions(ast.parse(src))} == walked and len(walked) == 12
