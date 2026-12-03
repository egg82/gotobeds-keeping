"""A tester's live save must keep replaying to where she left it: on a new build the stored log is replayed from its seed
(`api/save_views.py`, `replayed`), so a rules change that refuses her log, or moves where it lands, changes her game
under her. `save6.json` is her log as stored (the `name` command's text replaced) and the end state the live build
reached. A change that must move it migrates the log or accepts the old command in replay; it never edits the fixture.
`resume.json` is what she sees on resuming there, captured from the API by `capture.py`: the state view (the counter
screen) and the grimoire's customers and notes pages. A state change she cannot see (a field no view draws) leaves it
equal, and the PR names that change; a change she can see fails here."""
import json
from pathlib import Path

from typing import Any

from gotobeds_app import engine
from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.views.grimoire import grimoire_view
from gotobeds_app.services import Services, shipped

SAVE = json.loads((Path(__file__).parent / "save6.json").read_text())
RESUME = json.loads((Path(__file__).parent / "resume.json").read_text())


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


def _resume(state: engine.State) -> dict[str, Any]:
    """What the API shows her at `state`, in `capture.py`'s shape."""
    services = Services()
    grimoire = grimoire_view(state, services.world, services.named).model_dump(mode="json")
    return {"state": state_view(0, state, services.world).model_dump(mode="json"), "customers": grimoire["customers"],
            "notes": {"ways": grimoire["ways"], "blank_list": grimoire["blank_list"]}}


def test_her_resume_view_is_the_one_captured_from_the_api():
    seen = _resume(_replayed())
    assert seen == RESUME
    # The control: one visible field changed, a line id on her wall's first note, is told apart.
    moved = json.loads(json.dumps(RESUME))
    moved["state"]["wants"][0]["line"]["id"] = "want_salt_now"
    assert seen != moved and RESUME["state"]["wants"][0]["line"]["id"] != "want_salt_now"
