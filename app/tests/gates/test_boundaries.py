"""Which top-level units (module or subpackage) of the app package may import which. Every import counts, a lazy one
inside a function too. A new edge fails until it is added to ALLOWED, and that is the moment to ask whether the code
belongs where it is; an entry nothing uses fails too, so the list stays what the code is. No import cycles.

The PURE units (the engine and the minigame rules) import nothing but themselves and the standard library: no other
unit, no third-party package, so they stay a pure function of their inputs (docs/systems/engine.md, "The engine")."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "gotobeds_app"
NAME = PKG.name

ALLOWED: dict[str, set[str]] = {
    "accounts": {"clock", "db", "logs", "saves"},
    "api": {"accounts", "build_header", "clock", "db", "engine", "logs", "saves", "services", "trace"},
    "content": {"engine", "minigames"},
    "db": {"logs"},
    "saves": {"clock", "db", "logs"},
    "services": {"accounts", "content", "engine", "saves"},
    "sim": {"content", "engine", "logs", "minigames"},
    "trace": {"db"},
    "web": {"build_header", "logs"},
}
PURE = {"engine", "minigames"}


def unit(path: Path) -> str:
    rel = path.relative_to(PKG)
    return rel.parts[0] if len(rel.parts) > 1 else rel.stem


def imports(source: str, module: str, is_package: bool = False) -> set[tuple[str, ...]]:
    """Every absolute module path one module imports, relative imports resolved against its dotted name."""
    parts = module.split(".")
    out: set[tuple[str, ...]] = set()
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Import):
            out |= {tuple(a.name.split(".")) for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                base = parts[: len(parts) - n.level + (1 if is_package else 0)]
            else:
                base = []
            target = base + (n.module.split(".") if n.module else [])
            if n.module and target != [NAME]:
                out.add(tuple(target))
            else:  # `from . import db` and `from gotobeds_app import db` name the units in the list
                out |= {(*target, a.name) for a in n.names}
    return out


def edges_of(source: str, module: str, is_package: bool = False) -> set[str]:
    own = module.split(".")[1] if "." in module else ""
    return {t[1] for t in imports(source, module, is_package) if len(t) > 1 and t[0] == NAME} - {own, "__init__"}


def impure_of(source: str, module: str, is_package: bool = False) -> set[str]:
    """What a PURE unit imports that is neither the standard library nor itself."""
    own = module.split(".")[:2]
    bad: set[str] = set()
    for t in imports(source, module, is_package):
        if list(t[:2]) == own or (t[0] in sys.stdlib_module_names and t[0] != NAME):
            continue
        bad.add(".".join(t))
    return bad


def dotted(path: Path) -> str:
    rel = path.relative_to(PKG.parent).with_suffix("")
    return ".".join(rel.parts[:-1] if rel.name == "__init__" else rel.parts)


def modules() -> list[Path]:
    return [p for p in sorted(PKG.rglob("*.py")) if p != PKG / "__init__.py"]


def edges() -> dict[str, set[str]]:
    known = {unit(p) for p in modules()}
    out: dict[str, set[str]] = {}
    for p in modules():
        found = edges_of(p.read_text(encoding="utf-8"), dotted(p), p.name == "__init__.py") & known
        if found:
            out.setdefault(unit(p), set()).update(found)
    return out


def cycles(graph: dict[str, set[str]]) -> list[set[str]]:
    """Every set of units that reach each other."""
    def reach(start: str) -> set[str]:
        seen: set[str] = set()
        todo = list(graph.get(start, set()))
        while todo:
            v = todo.pop()
            if v not in seen:
                seen.add(v)
                todo += graph.get(v, set())
        return seen
    found = {frozenset({v} | {w for w in reach(v) if v in reach(w)}) for v in graph if v in reach(v)}
    return sorted((set(c) for c in found), key=sorted)


def test_the_gate_sees_the_package():
    assert modules() and "logs" in {unit(p) for p in modules()}, f"no modules under {PKG}: the gate sees nothing"


def test_every_import_edge_is_allowed():
    new = sorted(f"{a} -> {b}" for a, bs in edges().items() for b in bs - ALLOWED.get(a, set()))
    assert not new, "imports not in ALLOWED (decide whether the code belongs here, then add the edge):\n" + "\n".join(new)


def test_every_allowed_edge_is_used():
    found = edges()
    stale = sorted(f"{a} -> {b}" for a, bs in ALLOWED.items() for b in bs - found.get(a, set()))
    assert not stale, "ALLOWED edges nothing uses (remove them):\n" + "\n".join(stale)


def test_no_cycles():
    assert cycles(ALLOWED) == []


def test_the_pure_units_import_only_themselves_and_the_stdlib():
    bad = sorted(
        f"{dotted(p)}: {sorted(found)}" for p in modules() if unit(p) in PURE
        if (found := impure_of(p.read_text(encoding="utf-8"), dotted(p), p.name == "__init__.py"))
    )
    assert not bad, "a pure unit imports something else:\n" + "\n".join(bad)


def test_this_test_can_fail():
    assert edges_of("from gotobeds_app.db import x\n", "gotobeds_app.api") == {"db"}
    assert edges_of("def f():\n    import gotobeds_app.web.page\n", "gotobeds_app.api") == {"web"}
    assert edges_of("from gotobeds_app import db, logs\n", "gotobeds_app.api") == {"db", "logs"}
    assert edges_of("from . import db, logs\n", "gotobeds_app.api") == {"db", "logs"}
    assert edges_of("from . import base\n", "gotobeds_app.saves.alpha") == set()
    assert edges_of("from ..db import conn\n", "gotobeds_app.saves.alpha") == {"db"}
    assert edges_of("from ..db import x\n", "gotobeds_app.saves", is_package=True) == {"db"}
    engine = "gotobeds_app.engine.day"
    assert impure_of("import random\nfrom . import slots\nfrom .chance import Bag\n", engine) == set()
    assert impure_of("from ..logs import info\n", engine) == {"gotobeds_app.logs"}
    assert impure_of("import gotobeds_app.db\nimport fastapi\n", engine) == {"gotobeds_app.db", "fastapi"}
    assert cycles({"a": {"b"}, "b": {"c"}}) == []
    assert cycles({"a": {"b"}, "b": {"a"}, "c": {"c"}}) == [{"a", "b"}, {"c"}]
