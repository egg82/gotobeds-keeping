"""Format 6 to 7 retires `echo_bryony_gran_tired` (#817): a checkpoint that named it loads without it, and nothing else
of the state moves."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades

GOLDEN = Path(__file__).with_name("golden") / "6"
GONE = "echo_bryony_gran_tired"


def test_a_checkpoint_naming_the_scene_loses_it_and_the_rest_is_untouched():
    raw: Any = json.loads(next(GOLDEN.glob("*-end.json")).read_text())
    stored: Wire = raw
    assert GONE not in json.dumps(stored), "the control: the golden never named it"
    lists: dict[str, list[str]] = {k: raw[k] for k in ("next_up", "passed", "wants", "wants_passed")}
    planted: Wire = {**stored, "next_up": [GONE, *lists["next_up"]], "passed": [*lists["passed"], GONE],
                     "wants": [*lists["wants"], GONE], "wants_passed": [GONE, *lists["wants_passed"]],
                     "results": [*raw["results"], [GONE, "seen"]]}
    got = upgrades.UPGRADES[6].run(planted)
    assert GONE not in json.dumps(got)
    assert got == stored
    assert upgrades.state_from_stored(6, planted) is not None


def test_the_step_names_the_id_it_retires():
    assert GONE in upgrades.retired().get("beat", set())
