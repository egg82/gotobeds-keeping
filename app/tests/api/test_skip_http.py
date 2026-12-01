"""A chapter skip over HTTP: the end-slot preview shows the days it passes and the shop's line, and the `end_slot` that
follows passes exactly those days and says that line. The shipped content plus a played day after the arc's end."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.engine import to_wire
from gotobeds_app.sim import play
from tests.sim_contract.lib import LATER, with_later_day

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def test_the_preview_shows_the_skip_and_the_end_slot_passes_those_days(make_client: Maker,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    lib = with_later_day()
    monkeypatch.setattr("gotobeds_app.services.shipped", lambda: lib)
    client = make_client(1)
    save_id = client.post("/api/saves", headers=W).json()["save_id"]
    log = play(lib, 1, "diligent", 7).log
    for n, command in enumerate(log):
        kind, payload = to_wire(command)
        sent = client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": n, "kind": kind, "payload": payload})
        assert sent.status_code == 200
    n = len(log)
    while (state := client.get(f"/api/saves/{save_id}/state").json())["slot"] != "night":
        n += client.post(f"/api/saves/{save_id}/commands", headers=W,
                         json={"after": n, "kind": "end_slot", "payload": {}}).status_code == 200
    assert (state["day"], state["ledger"]) == (7, [])
    preview = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    assert [d["day"] for d in preview["skipped"]] == list(range(8, LATER)) and preview["arrives"]["day"] == LATER
    line = preview["skip_line"]
    assert (line["id"], line["speaker"]["kind"]) == ("week_one_quiet", "shop") and line["spans"][0]["text"]
    result = client.post(f"/api/saves/{save_id}/commands", headers=W,
                         json={"after": n, "kind": "end_slot", "payload": {}}).json()
    assert result["passed"] == preview["skipped"] and result["said"] == [line]
    assert (result["state"]["day"], result["state"]["slot"]) == (LATER, "morning")
    assert client.get(f"/api/saves/{save_id}/end-slot-preview").json()["skipped"] == []
