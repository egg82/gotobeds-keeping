"""Captures the API's real answers for the releasing tests: python client/test/unthreading/fixtures/capture.py <database
url> <test dir>, from app/, into <test dir>/unthreading. It plays the shipped content (saves dealt SEED, the sim's diligent
player until Maud's guided releasing is owed at night, `abner_maud_sleep`; a second save, the obliging player until
Gran's one-tap releasing is, `nan_undo_gran`; a third, where that releasing waits until the night it falls due; and the
diligent player again until each of Maud's one-tap partial releasings is, `PARTS`) through the real app in process, over the given database, and writes each
answer as the bare response body. Run again after the contract changes."""
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

SEED = 8  # the save is dealt from this seed, so a recapture of unchanged code writes the same bytes
W = {"Origin": "https://testserver"}
GUIDED = ("diligent", "abner_maud_sleep")
ONE_TAP = ("obliging", "nan_undo_gran")
PARTS = {"maud_yesterday_night": ("diligent", "abner_maud_yesterday"), "maud_years_night": ("diligent", "abner_maud_years")}
LAST_NIGHT = 88  # the night Gran's releasing falls due; the morning after it, day 89, brings several back


def main(database: str, out: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    os.environ["DATABASE_URL"] = database
    import psycopg
    from gotobeds_app import engine
    from gotobeds_app.api.app import create_app
    from gotobeds_app.services import shipped
    from tests.api.seeding.played import listed, until
    from tests.api.seeded import seed, world_of
    from tests.api.test_make_http import Save

    app = create_app()
    with TestClient(app, base_url="https://testserver") as client:
        def night_of(player: str, visit: str) -> Save:
            save = Save.of(client, client.post("/api/saves", headers=W).json()["save_id"])
            with psycopg.connect(database, autocommit=True) as db:  # the API deals a random seed and has no field to name one
                assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save.id)).rowcount == 1
            world = world_of(save)
            seed(save, until(shipped(), world, player, SEED, listed(engine.release_work, world, visit)))
            return save

        def write(name: str, body: object) -> None:
            (Path(out) / "unthreading" / "fixtures" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
            print(name)

        save = night_of(*GUIDED)
        night = save.state()
        [work] = [w for w in night["release_work"] if w["visit"] == GUIDED[1]]
        write("release_night", night)
        table = client.get(f"/api/saves/{save.id}/unthreadings/{work['release']}").json()
        write(work["release"], table)
        charms = [s["charm"] for s in table["guide"] if s["act"] == "take"]
        released = save.send("unthread", {"visit": GUIDED[1], "charms": charms})
        assert released.status_code == 200, released.text
        write("released", released.json())
        tapped = night_of(*ONE_TAP).state()
        assert [w["one_tap"] for w in tapped["release_work"] if w["visit"] == ONE_TAP[1]] == [True]
        write("one_tap_night", tapped)
        held = night_of(*ONE_TAP)  # Gran's releasing is let wait: on its last night, the morning slept through has people in it
        seed(held, lambda s: None if (s.day, s.slot) == (LAST_NIGHT, engine.Slot.NIGHT) else engine.EndSlot())
        waiting = held.state()
        assert [w["later"] != [] for w in waiting["release_work"] if w["visit"] == ONE_TAP[1]] == [True]
        write("later_night", waiting)
        for name, (player, visit) in PARTS.items():
            let_out = night_of(player, visit).state()
            assert [w["one_tap"] for w in let_out["release_work"] if w["visit"] == visit] == [True]
            write(name, let_out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
