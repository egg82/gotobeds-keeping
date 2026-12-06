"""Captures the API's real answers for the forgetting tests: python client/test/forgetting/fixtures/capture.py <database
url> <test dir>, from app/, into <test dir>/forgetting/fixtures. It plays the back-room forgetting fixture world (tests/back_room_contract/test_forgetting.py), whose
cases the surface tests name, through the real app in process, over the given database, and writes each answer as the
bare response body. Run again after the contract changes."""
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
    from gotobeds_app.content.forgettings import forget_tables_of
    from tests.back_room_contract.test_forgetting import world
    from tests.minigames.forget.sample import bundle, first
    from tests.sim_contract.lib import library

    app = create_app()
    smokes = {i: library().forgettings[i] for i in ("wilf_sickroom", "bells_sickroom")}
    tables = forget_tables_of({"first": first(), "bundle": bundle(), **smokes})
    app.state.services = replace(app.state.services, world=world(), forgettings=tables)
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
            (Path(out) / "forgetting" / "fixtures" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        send("make", recipe="tea")
        send("serve", visit="v_pat", condition="c1", remedy="renew")
        while client.get(f"/api/saves/{save}/state").json()["slot"] != "night":
            send("end_slot")
        write("forget_night", client.get(f"/api/saves/{save}/state").json())
        write("first", client.get("/api/forgettings/first").json())
        write("wilf_sickroom", client.get("/api/forgettings/wilf_sickroom").json())
        write("bells_sickroom", client.get("/api/forgettings/bells_sickroom").json())
        write("forgotten", send("burn", visit="v_pat", light="door", wet=None, cut="door_son"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
