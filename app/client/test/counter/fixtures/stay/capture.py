"""Captures the End sheet's preview for a commission whose object stays: python client/test/counter/fixtures/stay/capture.py
<database url> <test dir>, from app/, into <test dir>/counter/fixtures/stay. It plays the shipped content in process (the
sim's obliging player until Wat's First bottle is owed at night, `wat_teaches_calling`, then nights ended without
working it) and writes the preview on the night the commission falls due (`on`) and on the night the band's stay ends
(`gone`), each as the bare response body."""
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 8
W = {"Origin": "https://testserver"}
VISIT = "wat_teaches_calling"


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app import engine
    from gotobeds_app.api.app import create_app
    from gotobeds_app.services import shipped
    from tests.api.seeding.played import listed, until
    from tests.api.seeded import seed, world_of
    from tests.api.test_make_http import Save

    with TestClient(create_app(), base_url="https://testserver") as client:
        save = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
        with psycopg.connect(database, autocommit=True) as db:
            assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save.id)).rowcount == 1
        world = world_of(save)
        seed(save, until(shipped(), world, "obliging", SEED, listed(engine.call_work, world, VISIT)))

        def let_pass(stop):
            def step(state):
                if stop(state):
                    return None
                return engine.Next() if engine.counter(state, world) else engine.EndSlot()
            return step

        def due_tonight(state):
            return state.slot is engine.Slot.NIGHT and any(o.visit == VISIT and o.due == state.day for o in state.ledger)

        seed(save, let_pass(due_tonight))
        write(out, "on", save.client.get(f"/api/saves/{save.id}/end-slot-preview").json())

        def last_night(state):
            return state.slot is engine.Slot.NIGHT and any(
                w.visit == VISIT and w.stays_until == state.day for w in engine.call_work(state, world))

        seed(save, let_pass(last_night))
        write(out, "gone", save.client.get(f"/api/saves/{save.id}/end-slot-preview").json())


def write(out: str, name: str, body: object) -> None:
    folder = Path(out) / "counter" / "fixtures" / "stay"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"end_slot_preview_{name}.json").write_text(json.dumps(body, indent=1) + "\n")
    print(name)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
