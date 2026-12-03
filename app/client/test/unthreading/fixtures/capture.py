"""Captures the API's real answers for the releasing tests: python client/test/unthreading/fixtures/capture.py <database
url>, from app/. It plays the back-room releasing fixture world (tests/back_room_contract/test_release.py), whose cases
the surface tests name, through the real app in process, over the given database (a second save owes the one-tap
releasing, the mock-up's Maud's keeping), and writes each
answer as the bare response body. Run again after the contract changes."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

OUT = Path(__file__).resolve().parent
W = {"Origin": "https://testserver"}


def main(database: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    os.environ["DATABASE_URL"] = database
    from gotobeds_app.api.app import create_app
    from gotobeds_app.content import Unthreading
    from tests.back_room_contract.test_release import world
    from tests.minigames.unthread.sample import first, maud

    app = create_app()
    unthreads = {"first": Unthreading("r", first()), "maud": Unthreading("r", maud())}
    app.state.services = replace(app.state.services, world=world(), unthreads=unthreads)
    with TestClient(app, base_url="https://testserver") as client:
        saves = [client.post("/api/saves", headers=W).json()["save_id"]]
        log = [0]

        def send(kind: str, **payload: object) -> object:
            r = client.post(f"/api/saves/{saves[-1]}/commands", headers=W, json={"after": log[0], "kind": kind, "payload": payload})
            assert r.status_code == 200, r.text
            log[0] += 1
            return r.json()

        def to_night(remedy: str) -> object:
            send("serve", visit="v_pat", condition="c1", remedy=remedy)
            while client.get(f"/api/saves/{saves[-1]}/state").json()["slot"] != "night":
                send("end_slot")
            return client.get(f"/api/saves/{saves[-1]}/state").json()

        def write(name: str, body: object) -> None:
            (OUT / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        write("release_night", to_night("renew"))
        write("first", client.get(f"/api/saves/{saves[-1]}/unthreadings/first").json())
        write("released", send("unthread", visit="v_pat", charms=["lead"]))
        saves.append(client.post("/api/saves", headers=W).json()["save_id"])
        log[0] = 0
        write("one_tap_night", to_night("real"))


if __name__ == "__main__":
    main(sys.argv[1])
