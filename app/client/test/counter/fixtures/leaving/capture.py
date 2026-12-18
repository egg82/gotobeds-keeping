"""Captures a visitor left standing as the slot moves on: python client/test/counter/fixtures/leaving/capture.py
<database url> <test dir>, from app/, into <test dir>/counter/fixtures/leaving. It plays the shipped content in process,
each beat let go and each slot ended until the beat is at the counter, and writes the state with them there (`<name>_here`)
and the bare answer to the command that leaves them (`<name>_left`): Ivy on a Friday afternoon with play landing on the
Tuesday, Hob with play landing the same night, and Ivy again as a wait passes the days."""
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 7
W = {"Origin": "https://testserver"}
LEFT = {
    "ivy": ("ivy_bottle", "end_slot", {}),
    "hob": ("hob_bottle", "end_slot", {}),
    "wait": ("ivy_stomach_bad", "wait_for", {"target": "cobb"}),
}


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app import engine
    from gotobeds_app.api.app import create_app
    from tests.api.seeded import seed, world_of
    from tests.api.test_make_http import Save

    with TestClient(create_app(), base_url="https://testserver") as client:
        for name, (beat, kind, payload) in LEFT.items():
            save = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
            with psycopg.connect(database, autocommit=True) as db:
                assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save.id)).rowcount == 1
            world = world_of(save)

            def step(state, beat=beat):
                here = engine.counter(state, world)
                return None if here == beat else engine.EndSlot() if here is None else engine.Next()

            seed(save, step)
            write(out, f"{name}_here", save.state())
            left = save.send(kind, payload)
            assert left.status_code == 200, (name, left.status_code)
            write(out, f"{name}_left", left.json())


def write(out: str, name: str, body: object) -> None:
    folder = Path(out) / "counter" / "fixtures" / "leaving"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
    print(name)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
