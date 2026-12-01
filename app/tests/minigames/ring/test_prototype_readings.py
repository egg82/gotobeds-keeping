"""The port reads every ring the way the Brewing Table mock-up does. `prototype_readings.json` was recorded from the
mock-up's own `RING.keepVerdict` over its Kit's keeping charms: every full six-place ring, and rings with places left
empty. Our verdict names are the mock-up's."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.minigames.ring import Plan, case_from_data, reading

RECORDED = json.loads((Path(__file__).parent / "prototype_readings.json").read_text())


def _case() -> Any:
    charms = [{"id": i, "name": i, "kind": c["kind"], "rule": "r", **({"names": c["names"], "asks": c["asks"]} if c["kind"] == "name" else {})}
              for i, c in RECORDED["charms"].items()]
    return case_from_data({
        "id": "recorded", "places": 6, "charms": charms, "subjects": [{"id": RECORDED["subject"], "name": "s"}],
        "goal": RECORDED["subject"], "holds": {"fast": "a", "asked": "b"}, "cost": {"years": 0, "source": "test"},
    })


def test_the_recording_covers_every_verdict_and_partial_rings() -> None:
    rings: dict[str, str] = RECORDED["rings"]
    assert set(rings.values()) == {"fast", "asked", "unheld", "freed"}
    assert sum("-" not in k for k in rings) == 720 and sum("-" in k for k in rings) > 300


def test_every_recorded_ring_reads_as_the_mock_up_read_it() -> None:
    case = _case()
    wrong = [(k, v, got) for k, v in RECORDED["rings"].items()
             if (got := reading(case, Plan(tuple(None if x == "-" else x for x in k.split(" ")))).verdict) != v]
    assert wrong == []
