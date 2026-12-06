"""The page mirrors the forgetting `reading` in TypeScript (client/src/forgetting/reading.ts). Its test reads
client/test/forgetting/fixtures/readings.json, generated here from the Python rules over every plan of the prototype's
First and seven-herb bundle, the shipped First and the two shipped smokes, including the plans that light moss or nothing. This test fails when
that file is not what the rules give; regenerate it with `python -m tests.minigames.forget.test_client_readings` from
app/."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.content.forgettings import forget_table_of
from gotobeds_app.minigames.forget import Case, Plan, plans, reading
from tests.minigames.forget.sample import bundle, first
from tests.sim_contract.lib import library

APP = Path(__file__).resolve().parents[3]
FIXTURE = APP / "client" / "test" / "forgetting" / "fixtures" / "readings.json"


def table_of(case: Case) -> dict[str, Any]:
    """The case as `GET /api/forgettings/{id}` gives it, without the guide (the reading never reads it)."""
    t = forget_table_of(case)
    return {
        "id": t.id, "everyday": t.smoke, "burn": list(t.burn), "spare": list(t.spare), "wish": t.wish, "guide": [], "done": "",
        "herbs": [{"id": h.id, "short": h.short, "memory": h.memory, "effect": h.effect, "icon": h.icon, "kind": h.kind, "catches_from": h.catches_from,
                   "passes_to": h.passes_to, "rule": h.rule, "x": h.x, "y": h.y} for h in t.herbs],
        "height": t.height,
        "ties": [{"id": i, "herbs": [a, b]} for i, a, b in t.ties],
    }


def readings_of(case: Case) -> list[dict[str, Any]]:
    every = [Plan(None, None, None), *plans(case)]
    out: list[dict[str, Any]] = []
    for p in every:
        r = reading(case, p)
        out.append({"plan": {"light": p.light, "wet": p.wet, "cut": p.cut}, "burnt": list(r.burnt), "via": dict(r.via),
                    "status": r.status, "verdict": r.verdict})
    return out


def generated() -> list[dict[str, Any]]:
    shipped = [library().forgettings[i] for i in ("lettice_brother", "wilf_sickroom", "bells_sickroom")]
    return [{"table": table_of(c), "readings": readings_of(c)} for c in (first(), bundle(), *shipped)]


def test_the_page_fixture_is_what_the_rules_give() -> None:
    assert json.loads(FIXTURE.read_text()) == generated()


def test_the_fixture_covers_every_status_and_verdict() -> None:
    readings = [r for case in generated() for r in case["readings"]]
    assert {r["status"] for r in readings} == {"unlit", "smoulders", "spoiled", "short", "forgotten"}
    assert {r["verdict"] for r in readings} == {None, "done", "wish_kept", "wish_lost"}


if __name__ == "__main__":
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(generated(), separators=(",", ":")) + "\n")
    print(f"wrote {FIXTURE}")
