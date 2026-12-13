"""Captures the API's real answers for the bottle tests: python client/test/bottle/fixtures/capture.py <database url>
<test dir>, from app/, into <test dir>/bottle/fixtures. It plays the shipped content (a save dealt SEED, the sim's
obliging player until Wat's First bottle is owed at night, `wat_teaches_calling`; a second save, the diligent player,
until that First has lapsed and stays) through the real app in process, over the given database, and writes each answer as the bare response body. The tests' two hand-made tables, `first` and `lettice`
(tests/minigames/bottle/sample.py), are served beside the shipped ones for the surface's rules. Run again after the contract
changes."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 8  # the save is dealt from this seed, so a recapture of unchanged code writes the same bytes
W = {"Origin": "https://testserver"}
VISIT = "wat_teaches_calling"


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app import engine
    from gotobeds_app.api.app import create_app
    from gotobeds_app.content.callings import BottleCalling, bottle_tables_of
    from gotobeds_app.services import shipped
    from tests.api.seeding.played import lapsed_stay, listed, until
    from tests.api.seeded import seed, world_of
    from tests.api.test_make_http import Save
    from tests.minigames.bottle.sample import first, lettice

    app = create_app()
    samples = bottle_tables_of({"first": BottleCalling("band", first()), "lettice": BottleCalling("jory", lettice())})
    app.state.services = replace(app.state.services, bottles={**app.state.services.bottles, **samples})
    with TestClient(app, base_url="https://testserver") as client:
        save = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
        with psycopg.connect(database, autocommit=True) as db:  # the API deals a random seed and has no field to name one
            assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save.id)).rowcount == 1
        world = world_of(save)
        seed(save, until(shipped(), world, "obliging", SEED, listed(engine.call_work, world, VISIT)))

        def write(name: str, body: object) -> None:
            (Path(out) / "bottle" / "fixtures" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        write("call_night", save.state())
        write("first", client.get("/api/callings/first").json())
        write("lettice", client.get("/api/callings/lettice").json())
        write("wat_browband", client.get("/api/callings/wat_browband").json())
        called = save.send("call_back", {"visit": VISIT, "layers": ["water", "honey"]})
        assert called.status_code == 200, called.text
        write("called", called.json())
        lapsed = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
        with psycopg.connect(database, autocommit=True) as db:
            assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, lapsed.id)).rowcount == 1
        seed(lapsed, lapsed_stay(shipped(), world, VISIT))
        write("lapsed_night", lapsed.state())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
