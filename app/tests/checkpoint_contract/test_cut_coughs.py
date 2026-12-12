"""Format 8 to 9 retires the cough visits #828 cut and their case facts: a checkpoint that named one loads without it,
and nothing else of the state moves."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.engine.stored.upgrades import CUT_COUGHS

GOLDEN = Path(__file__).with_name("golden") / "8"
GONE, FACT = "wilf_cough_dry", "case_wilf_cough_dry"
OWED = {"asking": False, "calls": None, "due": 40, "forgets": None, "outcome": "gave_coltsfoot", "owes": "coltsfoot_tea",
        "releases": None, "set_aside": False, "visit": GONE, "works": None}


def _ids(data: Wire) -> set[str]:
    return {i for i in (*CUT_COUGHS, *(f"case_{v}" for v in CUT_COUGHS)) if f'"{i}"' in json.dumps(data)}


def test_a_checkpoint_naming_a_cut_visit_everywhere_it_can_loses_it_and_the_rest_is_untouched():
    raw: Any = json.loads((GOLDEN / "diligent-1-day3-end.json").read_text())
    stored: Wire = raw
    assert _ids(stored) == set(), "the control: this golden never named one"
    planted: Wire = {**stored, "next_up": [GONE, *raw["next_up"]], "passed": [*raw["passed"], GONE],
                     "wants": [GONE], "wants_passed": [GONE], "let_go": [GONE],
                     "results": [*raw["results"], [GONE, "gave_coltsfoot"]], "terms": [[GONE, "t"]],
                     "diagnosed": [*raw["diagnosed"], [GONE, "dry", "coltsfoot"]],
                     "first_cases": [*raw["first_cases"], ["wilf", 30, GONE]],
                     "learned": [*raw["learned"], [FACT, 30]], "ledger": [OWED]}
    got = upgrades.UPGRADES[8].run(planted)
    assert _ids(got) == set()
    assert got == stored
    assert upgrades.state_from_stored(8, planted) is not None


def test_a_golden_that_met_them_keeps_every_other_row():
    raw: Any = json.loads((GOLDEN / "obliging-5-day200-end.json").read_text())
    named = _ids(raw)
    assert named, "the control: this golden met a cut visit"
    got: Any = upgrades.UPGRADES[8].run(raw)
    assert _ids({k: v for k, v in got.items() if k != "said"}) == set()
    assert len(got["results"]) == len([r for r in raw["results"] if r[0] not in CUT_COUGHS]) < len(raw["results"])
    assert {k for k in raw if got[k] != raw[k]} <= {"results", "diagnosed", "first_cases", "learned"}


def test_the_step_names_the_ids_it_retires():
    retired = upgrades.retired()
    assert CUT_COUGHS <= retired.get("beat", set()) and FACT in retired.get("entry", set())
