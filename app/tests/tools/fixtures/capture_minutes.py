"""Captures `minutes_gaps.json`, what the running API measured, for tools/play_minutes.py's test: each of RUNS sent
command by command over HTTP as its own save, with pauses between, then the seconds the API stamped between each
command and the one before it. Only the gaps are kept: the test plays the same runs on the shipped content and stamps
the commands from them, so a content change cannot leave the fixture stale. Between them the two runs play every kind
the readout prices but `stay_up`, `find_clue`, `name` and `hand_over`, which the simulator's players never send (a
villager's return hands a remedy over now, `engine/counter/aside.py`). The pauses are
this script's, so the minutes it gives are not play; what the fixture holds is the server's own record of them.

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

RUNS = ((1, "obliging"), (14, "random"))
"""The obliging run plays every night working, a trade and waits; the random one also closes a terms asking."""
OUT = Path(__file__).with_name("minutes_gaps.json")


def capture(api: Api, db: Engine, seed: int, player: str, pause: random.Random) -> dict[str, object]:
    """One run stored as a save over HTTP, read back as the seconds between its stamped commands."""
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
    stamps = [c.committed_at for c in stored]
    assert all(s is not None for s in stamps)
    return {"seed": head.seed, "player": player, "gaps": [round((b - a).total_seconds(), 3)
                                                          for a, b in zip(stamps, stamps[1:]) if a and b]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--database", required=True, help="SQLAlchemy URL of the database the API uses")
    args = parser.parse_args()
    api, db, pause = Api(args.api), create_engine(args.database), random.Random(0)
    found = [capture(api, db, seed, player, pause) for seed, player in RUNS]
    OUT.write_text("{\n \"runs\": [\n" + ",\n".join("  " + json.dumps(r) for r in found) + "\n ]\n}\n")
    print(f"wrote {OUT.name}: {len(found)} runs")


if __name__ == "__main__":
    main()
