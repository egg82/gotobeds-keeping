"""Captures the API's real answers for the bottle tests: python client/test/bottle/fixtures/capture.py <database url>
<test dir>, from app/, into <test dir>/bottle/fixtures. It plays the back-room calling fixture world (tests/back_room_contract/test_call.py), whose cases the surface
tests name, through the real app in process, over the given database, and writes each answer as the bare response body.
Run again after the contract changes."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 7  # the save is dealt from this seed, so a recapture of unchanged code writes the same bytes
W = {"Origin": "https://testserver"}


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app.api.app import create_app
    from gotobeds_app.content.callings import BottleCalling, bottle_tables_of
    from tests.back_room_contract.test_call import world
    from tests.minigames.bottle.sample import first, lettice

    app = create_app()
    callings = {"first": BottleCalling("band", first()), "lettice": BottleCalling("jory", lettice())}
    app.state.services = replace(app.state.services, world=world(), bottles=bottle_tables_of(callings))
    with TestClient(app, base_url="https://testserver") as client:
        save = client.post("/api/saves", headers=W).json()["save_id"]
        with psycopg.connect(database, autocommit=True) as db:  # the API deals a random seed and has no field to name one
            assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save)).rowcount == 1
        log = [0]

        def send(kind: str, **payload: object) -> object:
            r = client.post(f"/api/saves/{save}/commands", headers=W, json={"after": log[0], "kind": kind, "payload": payload})
            assert r.status_code == 200, r.text
            log[0] += 1
            return r.json()

        def write(name: str, body: object) -> None:
            (Path(out) / "bottle" / "fixtures" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        send("serve", visit="v_pat", condition="c1", remedy="renew")
        while client.get(f"/api/saves/{save}/state").json()["slot"] != "night":
            send("end_slot")
        write("call_night", client.get(f"/api/saves/{save}/state").json())
        write("first", client.get("/api/callings/first").json())
        write("lettice", client.get("/api/callings/lettice").json())
        write("called", send("call_back", visit="v_pat", layers=["water", "honey"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
