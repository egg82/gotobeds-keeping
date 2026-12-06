"""The page mirrors the releasing `reading` in TypeScript (client/src/unthreading/reading.ts). Its test reads
client/test/unthreading/fixtures/readings.json, generated here from the Python rules over every plan of up to three
charms (allowed by the rules or not) of the mock-up's First, practice ring and Maud's keeping, of that keeping let
out by an earlier releasing (a subject settled, a charm gone), and of a ring released a visit at a time on each of its
two visits (another visit's charms inert, then a freed subject's charms gone). This test fails when that
file is not what the rules give; regenerate it with `python -m tests.minigames.unthread.test_client_readings` from
app/."""
import itertools
import json
from pathlib import Path
from typing import Any

from gotobeds_app.content.ring_tables import unthread_table_of
from gotobeds_app.minigames.ring.unthread import Case, Plan, case_from_data, reading
from tests.minigames.unthread.sample import first, let_out, maud, practice, second_visit, two_visits_data

APP = Path(__file__).resolve().parents[3]
FIXTURE = APP / "client" / "test" / "unthreading" / "fixtures" / "readings.json"
LONGEST = 3


def table_of(case: Case) -> dict[str, Any]:
    """The case as `GET /api/saves/{save_id}/unthreadings/{id}` gives it, without the guide (the reading never reads it)."""
    t = unthread_table_of(case)
    return {
        "id": t.id, "frees": list(t.frees), "settled": list(t.settled), "hours": t.hours, "guide": [], "done": "", "takes_off": [],
        "gone": list(t.gone), "inert": list(t.inert),
        "charms": [{"id": c.id, "name": c.name, "kind": c.kind, "names": c.names, "asks": c.asks, "rule": c.rule} for c in t.charms],
        "subjects": [{"id": i, "name": n} for i, n in t.subjects],
    }


def readings_of(case: Case) -> list[dict[str, Any]]:
    ids = [c.id for c in case.charms]
    out: list[dict[str, Any]] = []
    for n in range(LONGEST + 1):
        for plan in itertools.permutations(ids, n):
            r = reading(case, Plan(plan))
            out.append({
                "plan": list(plan), "left": list(r.left), "quiet": list(r.quiet), "status": r.status,
                "acts": [{"by": a.by, "on": a.on, "subject": a.subject, "kind": a.kind} for a in r.acts],
                "subjects": {s: {"state": v.state, "asked": v.asked, "rooted": v.rooted} for s, v in r.subjects.items()},
                "fates": dict(r.fates),
            })
    return out


def generated() -> list[dict[str, Any]]:
    cases = (first(), practice(), maud(), let_out(), case_from_data(two_visits_data()), second_visit())
    return [{"table": table_of(c), "readings": readings_of(c)} for c in cases]


def test_the_page_fixture_is_what_the_rules_give() -> None:
    assert json.loads(FIXTURE.read_text()) == generated()


def test_the_fixture_covers_every_status_and_fate() -> None:
    readings = [r for case in generated() for r in case["readings"]]
    assert {r["status"] for r in readings} == {"open", "released", "spoiled"}
    assert {f for r in readings for f in r["fates"].values()} == {"freed", "lost"}
    assert any(r["quiet"] and r["plan"] for r in readings)
    assert any(not r["plan"] and r["fates"] for r in readings)


if __name__ == "__main__":
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(generated(), separators=(",", ":")) + "\n")
    print(f"wrote {FIXTURE}")
