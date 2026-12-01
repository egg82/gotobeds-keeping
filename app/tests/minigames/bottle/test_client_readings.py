"""The page mirrors the witch bottle `reading` in TypeScript (client/src/bottle/reading.ts). Its test reads
client/test/bottle/fixtures/readings.json, generated here from the Python rules over every stack of distinct items up
to the bottle's layers of the tests' First and Lettice's bottle, and of the shipped First. This test fails when that
file is not what the rules give; regenerate it with `python -m tests.minigames.bottle.test_client_readings` from app/."""
import itertools
import json
from pathlib import Path
from typing import Any

from gotobeds_app.api.views.bottle import bottle_view
from gotobeds_app.content import load_content
from gotobeds_app.content.callings import bottle_table_of
from gotobeds_app.minigames.bottle import Call, Case, Plan, reading
from tests.minigames.bottle.sample import first, lettice

APP = Path(__file__).resolve().parents[3]
FIXTURE = APP / "client" / "test" / "bottle" / "fixtures" / "readings.json"


def _call(c: Call | None) -> dict[str, Any] | None:
    return None if c is None else {"who": list(c.who), "gentle": c.gentle, "far": c.far}


def readings_of(case: Case) -> list[dict[str, Any]]:
    ids = [i.id for i in case.items]
    out: list[dict[str, Any]] = []
    for n in range(case.layers + 1):
        for plan in itertools.permutations(ids, n):
            r = reading(case, Plan(plan))
            out.append({"plan": list(plan), "calls": [_call(c) for c in r.calls], "comes": list(r.comes),
                        "gentle": r.gentle, "status": r.status})
    return out


def generated() -> list[dict[str, Any]]:
    cases = (first(), lettice(), load_content().callings["wat_browband"].case)
    return [{"table": bottle_view(bottle_table_of(c)).model_dump(), "readings": readings_of(c)} for c in cases]


def test_the_page_fixture_is_what_the_rules_give() -> None:
    assert json.loads(FIXTURE.read_text()) == generated()


def test_the_fixture_covers_every_status_and_kind_of_call() -> None:
    readings = [r for case in generated() for r in case["readings"]]
    assert {r["status"] for r in readings} == {"open", "answered"}
    calls = [c for r in readings for c in r["calls"] if c is not None]
    assert any(c["far"] and not c["who"] for c in calls), "a way sundew opens with no call yet"
    assert any(c["gentle"] for c in calls) and any(c["far"] for c in calls) and any(not c["far"] for c in calls)


if __name__ == "__main__":
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(generated(), separators=(",", ":")) + "\n")
    print(f"wrote {FIXTURE}")
