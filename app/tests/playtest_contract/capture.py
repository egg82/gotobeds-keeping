"""Captures what the tester sees on resuming save 6, from the real API: python tests/playtest_contract/capture.py
<database url>, from app/. It plays her log (`save6.json`) from her seed through the app in process, over the given
database, and writes `resume.json`: the state view at her last command (the counter screen and all drawn around it) and
the grimoire's customers and notes pages, with `save_id`, the one field that differs on every capture, written as 0.
Run again only when a change is meant to move what she sees, and name that change in the PR."""
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
W = {"Origin": "https://testserver"}


def main(database: str) -> None:
    sys.path.insert(0, str(HERE.parents[1]))
    os.environ["DATABASE_URL"] = database
    from sqlalchemy import delete, update

    from gotobeds_app.api.app import create_app
    from gotobeds_app.db.tables import save_snapshots, saves

    save6 = json.loads((HERE / "save6.json").read_text())
    app = create_app()
    with TestClient(app, base_url="https://testserver") as client:
        for old in client.get("/api/saves").json()["saves"]:
            client.delete(f"/api/saves/{old['save_id']}", headers=W)
        save = client.post("/api/saves", headers=W).json()["save_id"]
        with app.state.database.engine.begin() as conn:
            conn.execute(delete(save_snapshots).where(save_snapshots.c.save_id == save))
            assert conn.execute(update(saves).where(saves.c.id == save, saves.c.commands == 0).values(seed=save6["seed"])).rowcount == 1
        for at, command in enumerate(save6["commands"]):
            r = client.post(f"/api/saves/{save}/commands", headers=W, json={"after": at, "kind": command["kind"], "payload": command["payload"]})
            assert r.status_code == 200, (at, r.text)
        state = client.get(f"/api/saves/{save}/state").json()
        grimoire = client.get(f"/api/saves/{save}/grimoire").json()
        client.delete(f"/api/saves/{save}", headers=W)
    resume = {"state": {**state, "save_id": 0}, "customers": grimoire["customers"],
              "notes": {"ways": grimoire["ways"], "blank_list": grimoire["blank_list"]}}
    (HERE / "resume.json").write_text(json.dumps(resume, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print("resume.json")


if __name__ == "__main__":
    main(sys.argv[1])
