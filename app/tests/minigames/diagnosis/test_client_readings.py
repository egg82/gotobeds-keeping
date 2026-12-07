"""The page mirrors `reading` in TypeScript (client/src/diagnosis/reading.ts). Its test reads
client/test/diagnosis/fixtures/readings.json, which is generated here from the Python rules over every way of marking
a shipped case's features and the sample case's. This test fails when that file is not what the rules give; regenerate
it with `python -m tests.minigames.diagnosis.test_client_readings` from app/."""
import itertools
import json
from pathlib import Path
from typing import Any

from gotobeds_app.minigames.diagnosis import Case, Plan, case_from_data, pencil, reading
from tests.minigames.diagnosis.sample import base_data

APP = Path(__file__).resolve().parents[3]
FIXTURE = APP / "client" / "test" / "diagnosis" / "fixtures" / "readings.json"
SHIPPED = APP / "gotobeds_app" / "content" / "data" / "cases.json"


def table_of(data: dict[str, Any]) -> dict[str, Any]:
    """The truth-free table, as `GET /api/saves/{id}/cases/{id}` gives it."""
    treats = data["treats"]
    return {
        "id": data["id"],
        "features": [{"ring": None, "record": None, **f} for f in data["features"]],
        "conditions": [{k: c[k] for k in ("id", "name", "ends", "has")} for c in data["conditions"]],
        "remedies": [{"id": r["id"], "name": r["name"], "treats": [c for c, ids in treats.items() if r["id"] in ids]}
                     for r in data["remedies"]],
        "dilemma": data.get("dilemma", False),
    }


def readings_of(case: Case) -> list[dict[str, Any]]:
    ids = [f.id for f in case.features]
    out: list[dict[str, Any]] = []
    for choice in itertools.product((None, "yes", "no"), repeat=len(ids)):
        plan = Plan()
        for feature, mark in zip(ids, choice, strict=True):
            plan = pencil(case, plan, feature, mark)
        r = reading(case, plan)
        out.append({"marks": dict(plan.marks),
                    "ruled_out": {c: list(fs) for c, fs in r.ruled_out.items()}, "surviving": list(r.surviving)})
    return out


def generated() -> list[dict[str, Any]]:
    cases = [d for d in json.loads(SHIPPED.read_text()) if d["id"] == "bryony_gran_tired"] + [base_data()]
    return [{"table": table_of(d), "readings": readings_of(case_from_data(d))} for d in cases]


def test_the_page_fixture_is_what_the_rules_give() -> None:
    assert json.loads(FIXTURE.read_text()) == generated()


def test_the_fixture_can_fail() -> None:
    """The control: the sample case has more than one mark that rules something out, so a mirror that ignored
    `either` or the clash direction would differ from it."""
    sample = generated()[1]["readings"]
    assert any(len(r["ruled_out"]) >= 2 for r in sample)
    assert any(len(r["surviving"]) == 1 for r in sample)


if __name__ == "__main__":
    FIXTURE.write_text(json.dumps(generated(), indent=1) + "\n")
