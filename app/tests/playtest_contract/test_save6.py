"""A tester's live save must keep replaying to where she left it: on a new build the stored log is replayed from its seed
(`api/save_views.py`, `replayed`), so a rules change that refuses her log, or moves where it lands, changes her game
under her. `save6.json` is her log as stored (the `name` command's text replaced) and the end state the live build
reached. A change that must move it migrates the log or accepts the old command in replay; it never edits the fixture."""
import json
from pathlib import Path

from gotobeds_app import engine
from gotobeds_app.services import shipped

SAVE = json.loads((Path(__file__).parent / "save6.json").read_text())


def _replayed() -> engine.State:
    log = [engine.from_wire(c["kind"], dict(c["payload"])) for c in SAVE["commands"]]
    return engine.replay(SAVE["seed"], log, shipped().world())


def test_the_tester_save_replays_to_the_day_slot_ledger_stock_and_results_she_left_it_at():
    wire = engine.state_to_wire(_replayed())
    assert {k: wire[k] for k in SAVE["end"]} == SAVE["end"]


def test_the_fixture_holds_her_whole_log_and_no_player_text():
    kinds = [c["kind"] for c in SAVE["commands"]]
    assert len(kinds) == 13 and kinds.count("name") == 1 and kinds[0] == "name"
    assert SAVE["commands"][0]["payload"]["name"] == "Tester"
    assert set(SAVE["end"]) == {"day", "slot", "ledger", "stock", "results"}
