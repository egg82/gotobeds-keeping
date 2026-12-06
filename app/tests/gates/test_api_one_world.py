"""An API test that seeds a save (`tests/api/seeded.py`) reads the engine through the save's own `World`
(`seeded.world_of`), never one built beside it. The engine keeps its readings per `World` by identity, so a second world
makes each side evict the other's at every command and the walk to a late day takes several times as long. Nothing is
held."""
import ast

from tests.gates.tree import ROOT, source

SEEDED = "tests.api.seeded"


def builds_a_world(text: str) -> bool:
    """The file calls `.world()` on something (`shipped().world()`), and imports the seeding helper."""
    tree = ast.parse(text)
    seeds = any(isinstance(n, ast.ImportFrom) and n.module == SEEDED for n in ast.walk(tree))
    return seeds and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "world"
                         for n in ast.walk(tree))


def api_tests() -> list[str]:
    return [p for p in source() if p.startswith("app/tests/api/") and p.endswith(".py")]


def test_the_gate_sees_the_api_tests_and_can_fail():
    assert "app/tests/api/seeded.py" in api_tests(), "the gate would pass on nothing"
    planted = "from tests.api.seeded import seed\nfrom gotobeds_app.services import shipped\nWORLD = shipped().world()\n"
    assert builds_a_world(planted)
    assert not builds_a_world("from tests.api.seeded import seed, world_of\nworld = world_of(save)\n")


def test_no_seeding_api_test_builds_its_own_world():
    found = [p for p in api_tests() if builds_a_world((ROOT / p).read_text(encoding="utf-8"))]
    assert not found, f"read the engine through seeded.world_of(save) instead of building a World: {found}"
