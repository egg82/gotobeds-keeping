"""No Python function grows past LIMIT lines, tests and tools included: large functions are where bugs hide. Nothing
is held. The client's TypeScript has its own gate beside its build (docs/engineering.md, "Structural gates")."""
import ast

from tests.gates.tree import ROOT, source

LIMIT = 80


def over(text: str, name: str) -> list[str]:
    found: list[str] = []
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if (n.end_lineno or n.lineno) - n.lineno + 1 > LIMIT:
                found.append(f"{name}:{n.name}")
    return found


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
