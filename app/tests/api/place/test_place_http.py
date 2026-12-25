"""A save's place over HTTP (api/place/routes.py): where the player is reading at the counter, kept beside the log so a
return to the save draws what was drawn, and never part of the game."""
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import delete, update

from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import save_places
from tests.api.test_make_http import Maker, Save

W = {"Origin": "https://testserver"}


def kept(save: Save) -> dict[str, Any]:
    """The place as `GET place` serves it, with what an open walk-through is drawn from (`walk`)."""
    got = save.client.get(f"/api/saves/{save.id}/place")
    assert got.status_code == 200
    return got.json()


def place(save: Save) -> dict[str, Any]:
    """The place itself, as a command's result carries it: no walk-through open, so no `walk`."""
    body = kept(save)
    assert body.pop("walk") is None
    return body


def put(save: Save, after: int, index: int, pages: bool = False) -> int:
    return save.client.post(f"/api/saves/{save.id}/place", headers=W,
                           json={"after": after, "index": index, "pages": pages}).status_code


def database(save: Save) -> Database:
    app = save.client.app
    assert isinstance(app, FastAPI)
    return app.state.database


def serve(save: Save) -> dict[str, Any]:
    sent = save.send("serve", {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    assert sent.status_code == 200
    return sent.json()


START: dict[str, Any] = {"said": [], "passed": [], "index": 0, "pages": False, "note": None, "screens": []}


def test_a_save_with_no_place_opens_at_the_start_of_its_beat(make_client: Maker):
    save = Save(make_client)
    assert place(save) == {"after": 0, **START}


def test_a_return_mid_talk_comes_back_to_the_same_line_and_the_reply_it_belongs_to(make_client: Maker):
    save = Save(make_client)
    result = serve(save)
    kept: dict[str, Any] = result["place"]
    assert [s["line"]["id"] for s in kept["said"]] == [line["id"] for line in result["said"]] and kept["said"]
    assert kept["said"][0]["people"][0]["id"] == "bryony", "her reply is drawn with her, though she has gone"
    assert (kept["after"], kept["index"]) == (1, 0)
    assert place(save) == kept
    assert put(save, 1, 2) == 204
    assert place(save) == {**kept, "index": 2}
    assert put(save, 1, 1) == 204, "the last write wins"
    assert place(save)["index"] == 1


def test_a_write_for_a_log_that_has_moved_on_is_left_alone(make_client: Maker):
    save = Save(make_client)
    assert put(save, 0, 3) == 204, "a save with no place takes one at its current log length"
    assert place(save)["index"] == 3
    serve(save)
    assert put(save, 0, 5) == 204
    assert place(save)["index"] == 0, "the page's late write for the older log changes nothing"


def test_a_place_whose_showing_no_longer_matches_falls_back_to_the_start(make_client: Maker):
    save = Save(make_client)
    serve(save)
    put(save, 1, 2)
    with database(save).engine.begin() as conn:
        conn.execute(update(save_places).values(showing="1:morning:a_beat_content_dropped"))
    assert place(save) == {"after": 1, **START}


def test_a_silent_command_in_the_same_showing_keeps_the_reading(make_client: Maker):
    save = Save(make_client)
    label = save.past_first().json()
    assert label["state"]["counter"]["beat"] == "sleep_tea_label"
    put(save, 1, 1)
    made = save.send("make", {"recipe": "sleep_tea"}).json()
    assert made["said"] == [] and made["state"]["counter"]["beat"] == "sleep_tea_label"
    assert (made["place"]["after"], made["place"]["index"]) == (2, 1)
    assert place(save) == made["place"]


def test_days_passed_keep_their_pages_open_until_closed(make_client: Maker):
    save = Save(make_client)
    save.past_first()
    waited = save.send("wait_for", {"target": "carter"}).json()
    kept = waited["place"]
    assert (kept["passed"], kept["pages"]) == (waited["passed"], True) and kept["passed"]
    put(save, kept["after"], 0, pages=False)
    assert place(save)["pages"] is False


def test_a_greyed_control_tapped_early_keeps_its_line_as_the_note(make_client: Maker):
    save = Save(make_client)
    assert save.send("name", {"name": "Ysolde", "gender": "she", "introduce": True}).status_code == 200
    intros = save.state()["introductions"]
    step = None if intros["step"] is None else intros["step"]["id"]
    greyed = next(g for g in intros["greyed"] if g["id"] != step)
    sent = save.send("introduce", {"intro": greyed["id"]}).json()
    assert sent["place"]["note"] == greyed["line"]
    assert place(save)["note"] == greyed["line"]


def test_the_place_is_not_game_state(make_client: Maker):
    save = Save(make_client)
    serve(save)
    with_place = save.client.get(f"/api/saves/{save.id}/state").json()
    for index in range(5):
        put(save, 1, index)
    assert save.client.get(f"/api/saves/{save.id}/state").json() == with_place, "writes never grow the log"
    with database(save).engine.begin() as conn:
        assert conn.execute(delete(save_places)).rowcount == 1
    assert save.client.get(f"/api/saves/{save.id}/state").json() == with_place, "replay is the same without the row"


def test_another_accounts_save_has_no_place_to_read_or_write(make_client: Maker):
    save = Save(make_client)
    other = make_client(1)
    assert other.get(f"/api/saves/{save.id}/place").status_code == 404
    assert other.post(f"/api/saves/{save.id}/place", headers=W, json={"after": 0, "index": 1, "pages": False}).status_code == 404
    assert put(save, 0, 0) == 204 and place(save)["index"] == 0


@pytest.mark.xfail(strict=True, reason="`after` is unbounded, so one past a Postgres integer answers a plain 500")
@pytest.mark.parametrize("after", [-1, 2147483648])
def test_a_place_written_at_a_log_length_no_log_has_is_a_bad_request(make_client: Maker, after: int):
    assert put(Save(make_client), after, 0) == 422
