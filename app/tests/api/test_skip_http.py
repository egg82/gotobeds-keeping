"""A chapter skip over HTTP: the end-slot preview shows the days it passes and the shop's line, and the `end_slot` that
follows passes exactly those days and says that line, in the shipped content."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.engine import to_wire
from gotobeds_app.sim import play
from tests.content.customers.story_world import story_library
from tests.sim_contract.lib import LATER, library

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def test_the_preview_shows_the_skip_and_the_end_slot_passes_those_days(make_client: Maker,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    lib = story_library(library())  # the sim's log is one seed's, and the save's seed is its own: no customer may differ
    monkeypatch.setattr("gotobeds_app.services.shipped", lambda: lib)
    client = make_client(1)
    save_id = client.post("/api/saves", headers=W).json()["save_id"]
    log = play(lib, 4, "diligent", 7).log  # a run that never takes Wilf's eel: eel and salt held keep every slot open
    for n, command in enumerate(log):
        kind, payload = to_wire(command)
        sent = client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": n, "kind": kind, "payload": payload})
        assert sent.status_code == 200
    n = len(log)
    state = client.get(f"/api/saves/{save_id}/state").json()
    assert (state["day"], state["slot"], state["ledger"]) == (7, "morning", [])  # the walk; its afternoon and night pass
    preview = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    assert [d["day"] for d in preview["skipped"]] == list(range(8, LATER)) and preview["arrives"]["day"] == LATER
    line = preview["skip_line"]
    assert (line["id"], line["speaker"]["kind"]) == ("week_one_quiet", "shop") and line["spans"][0]["text"]
    result = client.post(f"/api/saves/{save_id}/commands", headers=W,
                         json={"after": n, "kind": "end_slot", "payload": {}}).json()
    assert result["passed"] == preview["skipped"] and result["said"] == [line]
    assert (result["state"]["day"], result["state"]["slot"]) == (LATER, "morning")
    assert client.get(f"/api/saves/{save_id}/end-slot-preview").json()["skipped"] == []
