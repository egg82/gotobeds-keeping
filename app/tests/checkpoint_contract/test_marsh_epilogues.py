"""Format 12 to 13 retires `epi_josiah_refused_marsh` and `epi_maud_whole_marsh` (#1150: each waits on an answer given
after the last work that could bring the walk into the marsh, so neither could hold): a checkpoint that named them loads
without them, and nothing else of the state moves."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades

GOLDEN = Path(__file__).with_name("golden") / "12"
JOSIAH, MAUD = "epi_josiah_refused_marsh", "epi_maud_whole_marsh"


def test_a_checkpoint_naming_both_scenes_loses_them_and_the_rest_is_untouched():
    raw: Any = json.loads(next(GOLDEN.glob("*-end.json")).read_text())
    stored: Wire = raw
    assert not any(gone in json.dumps(stored) for gone in (JOSIAH, MAUD)), "the control: the golden never named them"
    lists: dict[str, list[str]] = {k: raw[k] for k in ("next_up", "passed", "wants", "wants_passed")}
    planted: Wire = {**stored, "next_up": [JOSIAH, *lists["next_up"], MAUD], "passed": [MAUD, *lists["passed"], JOSIAH],
                     "wants": [*lists["wants"], JOSIAH, MAUD], "wants_passed": [JOSIAH, MAUD, *lists["wants_passed"]],
                     "results": [[MAUD, "seen"], *raw["results"], [JOSIAH, "seen"]]}
    assert upgrades.UPGRADES[12].run(planted) == stored
    assert upgrades.state_from_stored(12, planted) is not None


def test_the_step_names_the_ids_it_retires():
    assert upgrades.UPGRADES[12].removes == {"beat": frozenset({JOSIAH, MAUD})}
