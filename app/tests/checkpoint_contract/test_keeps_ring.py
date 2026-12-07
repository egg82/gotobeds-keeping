"""Format 3 to 4 renames Abner's leave-the-ring result (#762): a format-3 golden carrying it loads at FORMAT with the new
result in its place, and nothing else of the state moves."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades

GOLDEN = Path(__file__).with_name("golden") / "3"


def test_a_recorded_leave_ring_reads_as_keeps_ring_and_the_rest_is_untouched():
    raw: Any = json.loads(next(GOLDEN.glob("*-end.json")).read_text())
    stored: Wire = raw
    results: list[object] = raw["results"]
    assert ["abner_maud_changing", "abner_leave_ring"] not in results, "the control: the golden never had it"
    planted: Wire = {**stored, "results": [*results, ["abner_maud_changing", "abner_leave_ring"]]}
    got = upgrades.UPGRADES[3].run(planted)
    assert got["results"] == [*results, ["abner_maud_changing", "abner_keeps_ring"]]
    assert {k: v for k, v in got.items() if k != "results"} == {k: v for k, v in planted.items() if k != "results"}
    assert upgrades.state_from_stored(3, planted) is not None


def test_the_step_names_the_id_it_retires():
    assert upgrades.retired().get("outcome") == {"abner_leave_ring"}
