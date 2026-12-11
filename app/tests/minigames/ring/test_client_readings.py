"""The page mirrors `reading` in TypeScript (client/src/threading/reading.ts). Its test reads
client/test/threading/fixtures/readings.json, which is generated here from the Python rules over every ring, full or
not, of the shipped Kit's keeping and the cottage's (whose side effect each reading says, `with_side`), and over a
deterministic slice of the six-place sample's (it has the lead and the
charm that asks), closed and then open (a daylight knot's thread). This test fails when that file is not what the rules give; regenerate it with
`python -m tests.minigames.ring.test_client_readings` from app/."""
import itertools
import json
from pathlib import Path
from dataclasses import replace
from typing import Any

from gotobeds_app.content.ring_tables import ring_table_of
from gotobeds_app.minigames.ring import Case, Plan, case_from_data, reading, with_side
from tests.minigames.ring.sample import base_data

APP = Path(__file__).resolve().parents[3]
FIXTURE = APP / "client" / "test" / "threading" / "fixtures" / "readings.json"
SHIPPED = APP / "gotobeds_app" / "content" / "data" / "threadings.json"
SAMPLE_STRIDE = 7
"""One ring in seven of the sample's 13,327: enough to cover every kind side by side, small enough to commit."""


def table_of(case: Case) -> dict[str, Any]:
    """The case as `GET /api/threadings/{id}` gives it, without the guide (the reading never reads it)."""
    t = ring_table_of(case, case.open)
    return {
        "id": t.id, "places": t.places, "goal": t.goal, "holds": list(t.holds), "guide": [], "done": "", "everyday": t.everyday, "thread": t.thread,
        "side": t.side, "goal_line": t.goal_line,
        "charms": [{"id": c.id, "name": c.name, "kind": c.kind, "names": c.names, "asks": c.asks, "rule": c.rule} for c in t.charms],
        "subjects": [{"id": i, "name": n} for i, n in t.subjects],
    }


def every_ring(case: Case) -> list[tuple[str | None, ...]]:
    ids = [c.id for c in case.charms]
    out: list[tuple[str | None, ...]] = []
    for filled in range(case.places + 1):
        for spots in itertools.combinations(range(case.places), filled):
            for picked in itertools.permutations(ids, filled):
                ring: list[str | None] = [None] * case.places
                for spot, charm in zip(spots, picked, strict=True):
                    ring[spot] = charm
                out.append(tuple(ring))
    return out


def readings_of(case: Case, stride: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ring in every_ring(case)[::stride]:
        r = reading(case, Plan(ring))
        out.append({
            "ring": list(ring), "quiet": list(r.quiet), "verdict": r.verdict,
            "acts": [{"by": a.by, "on": a.on, "subject": a.subject, "kind": a.kind} for a in r.acts],
            "subjects": {s: {"state": v.state, "asked": v.asked, "rooted": v.rooted} for s, v in r.subjects.items()},
            "side": with_side(case, r),
        })
    return out


def generated() -> list[dict[str, Any]]:
    shipped = [case_from_data(d) for d in json.loads(SHIPPED.read_text()) if d["id"] in ("kit_keeping", "cottage_keeping")]
    sample = case_from_data(base_data())
    pairs = [(c, 1) for c in shipped] + [(sample, SAMPLE_STRIDE), (replace(sample, open=True), SAMPLE_STRIDE)]
    return [{"table": table_of(c), "readings": readings_of(c, stride)} for c, stride in pairs]


def test_the_page_fixture_is_what_the_rules_give() -> None:
    assert json.loads(FIXTURE.read_text()) == generated()


def test_the_fixture_covers_the_shipped_case_the_lead_and_an_asked_hold() -> None:
    [shipped, cottage, sample, open_sample] = generated()
    assert shipped["table"]["id"] == "kit_keeping"
    assert cottage["table"]["side"] == "latch" and {r["side"] for r in cottage["readings"]} == {True, False}
    verdicts = {r["verdict"] for r in sample["readings"]}
    assert {"fast", "asked", "unheld", "freed"} <= verdicts
    assert any(r["quiet"] for r in sample["readings"])
    assert open_sample["table"]["everyday"] and not sample["table"]["everyday"]
    assert [r["verdict"] for r in open_sample["readings"]] != [r["verdict"] for r in sample["readings"]], "the ends tell them apart"


if __name__ == "__main__":
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(generated(), separators=(",", ":")) + "\n")
    print(f"wrote {FIXTURE}")
