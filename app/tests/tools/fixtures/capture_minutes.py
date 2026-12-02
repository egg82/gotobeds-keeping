"""Captures `minutes_save.json`, a save as the running API stores it, for tools/play_minutes.py's test: the obliging
player's seed-1 run sent command by command over HTTP, with pauses between, then the save's rows read back with the
time the API stamped on each. The pauses are this script's, so the minutes it gives are not play; what the fixture
holds is the server's own record of them.

    cd app && PYTHONPATH=.:../tools python tests/tools/fixtures/capture_minutes.py --api http://127.0.0.1:8991 \\
        --database postgresql+psycopg://…/scratch
"""
import argparse
import json
import random
import time
from pathlib import Path

from sqlalchemy import create_engine, update

from gotobeds_app import engine
from gotobeds_app.db import saves as rows
from gotobeds_app.db.tables import saves
from gotobeds_app.services import shipped
from gotobeds_app.sim.main import target_day
from gotobeds_app.sim.run import play
from replay_cost import Api

SEED, PLAYER = 1, "obliging"
OUT = Path(__file__).with_name("minutes_save.json")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--database", required=True, help="SQLAlchemy URL of the database the API uses")
    args = parser.parse_args()
    library = shipped()
    log = play(library, SEED, PLAYER, target_day(library)).log
    api, db = Api(args.api), create_engine(args.database)
    status, made, _ = api.call("POST", "/api/saves")
    assert status == 201, (status, made)
    save_id = int(str(made["save_id"]))
    with db.begin() as conn:
        conn.execute(update(saves).where(saves.c.id == save_id).values(seed=SEED))
    pause = random.Random(0)
    for i, command in enumerate(log):
        time.sleep(pause.uniform(0.05, 0.6))
        kind, payload = engine.to_wire(command)
        status, body, _ = api.call("POST", f"/api/saves/{save_id}/commands", {"after": i, "kind": kind, "payload": payload})
        assert status == 200, (i, status, body)
    with db.connect() as conn:
        found = rows.timed_log(conn, save_id)
    assert found is not None
    head, stored = found
    OUT.write_text(json.dumps({"seed": head.seed, "commands": [
        {"position": c.position, "kind": c.kind, "payload": c.payload,
         "committed_at": None if c.committed_at is None else c.committed_at.isoformat()} for c in stored]}, indent=1) + "\n")
    print(f"wrote {OUT.name}: {len(stored)} commands")


if __name__ == "__main__":
    main()
