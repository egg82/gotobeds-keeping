"""Captures `minutes_save.json`, saves as the running API stores them, for tools/play_minutes.py's test: each of RUNS
sent command by command over HTTP as its own save, with pauses between, then the save's rows read back with the time
the API stamped on each. Between them the two runs play every kind the readout prices but `stay_up`, `find_clue`
and `name`, which the simulator's players never send. The pauses are this script's, so the minutes it gives are not
play; what the fixture holds is the server's own record of them.

    cd app && PYTHONPATH=.:../tools python tests/tools/fixtures/capture_minutes.py --api http://127.0.0.1:8991 \\
        --database postgresql+psycopg://…/scratch
"""
import argparse
import json
import random
import time
from pathlib import Path

from sqlalchemy import Engine, create_engine, update

from gotobeds_app import engine
from gotobeds_app.db import saves as rows
from gotobeds_app.db.tables import saves
from gotobeds_app.services import shipped
from gotobeds_app.sim.main import target_day
from gotobeds_app.sim.run import play
from replay_cost import Api

RUNS = ((1, "obliging"), (1, "random"))
"""The obliging run plays every night working, a trade and waits; the random one also closes a terms asking."""
OUT = Path(__file__).with_name("minutes_save.json")


def capture(api: Api, db: Engine, seed: int, player: str, pause: random.Random) -> dict[str, object]:
    """One run stored as a save over HTTP, read back as the fixture holds it."""
    library = shipped()
    log = play(library, seed, player, target_day(library)).log
    status, made, _ = api.call("POST", "/api/saves")
    assert status == 201, (status, made)
    save_id = int(str(made["save_id"]))
    with db.begin() as conn:
        conn.execute(update(saves).where(saves.c.id == save_id).values(seed=seed))
    for i, command in enumerate(log):
        time.sleep(pause.uniform(0.05, 0.4))
        kind, payload = engine.to_wire(command)
        status, body, _ = api.call("POST", f"/api/saves/{save_id}/commands", {"after": i, "kind": kind, "payload": payload})
        assert status == 200, (i, status, body)
    with db.connect() as conn:
        found = rows.timed_log(conn, save_id)
    assert found is not None
    head, stored = found
    return {"seed": head.seed, "commands": [
        {"position": c.position, "kind": c.kind, "payload": c.payload,
         "committed_at": None if c.committed_at is None else c.committed_at.isoformat()} for c in stored]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--database", required=True, help="SQLAlchemy URL of the database the API uses")
    args = parser.parse_args()
    api, db, pause = Api(args.api), create_engine(args.database), random.Random(0)
    found = [capture(api, db, seed, player, pause) for seed, player in RUNS]
    OUT.write_text(json.dumps({"saves": found}, indent=1) + "\n")
    print(f"wrote {OUT.name}: {len(found)} saves")


if __name__ == "__main__":
    main()
