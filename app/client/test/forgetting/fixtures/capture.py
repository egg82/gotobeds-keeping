"""Captures the API's real answers for the forgetting tests: python client/test/forgetting/fixtures/capture.py <database
url> <test dir>, from app/, into <test dir>/forgetting. It plays the shipped content (a save dealt SEED, the sim's obliging
player until Lettice's forgetting is owed at night, `lettice_forget`) through the real app in process, over the given
database, and writes each answer as the bare response body. The tests' two hand-made tables, `first` and `bundle`
(tests/minigames/forget/sample.py), are served beside the shipped ones for the surface's rules. Run again after the
contract changes."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 7  # the save is dealt from this seed, so a recapture of unchanged code writes the same bytes
W = {"Origin": "https://testserver"}
VISIT = "lettice_forget"


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app import engine
    from gotobeds_app.api.app import create_app
    from gotobeds_app.content.forgettings import forget_tables_of
    from gotobeds_app.services import shipped
    from tests.api.seeding.played import listed, until
    from tests.api.seeded import seed, world_of
    from tests.api.test_make_http import Save
    from tests.minigames.forget.sample import bundle, first

    app = create_app()
    samples = forget_tables_of({"first": first(), "bundle": bundle()})
    app.state.services = replace(app.state.services, forgettings={**app.state.services.forgettings, **samples})
    with TestClient(app, base_url="https://testserver") as client:
        save = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
        with psycopg.connect(database, autocommit=True) as db:  # the API deals a random seed and has no field to name one
            assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save.id)).rowcount == 1
        world = world_of(save)
        seed(save, until(shipped(), world, "obliging", SEED, listed(engine.forget_work, world, VISIT)))

        def write(name: str, body: object) -> None:
            (Path(out) / "forgetting" / "fixtures" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        write("forget_night", save.state())
        for case in ("first", "lettice_brother", "wilf_sickroom", "bells_sickroom"):
            write(case, client.get(f"/api/forgettings/{case}").json())
        burnt = save.send("burn", {"visit": VISIT, "light": "door", "wet": None, "cut": "door_son"})
        assert burnt.status_code == 200, burnt.text
        write("forgotten", burnt.json())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
