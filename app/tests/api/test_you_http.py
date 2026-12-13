"""Naming the player through HTTP: the command is the save's first and replays, bad names are refused and written
nowhere, the page is told what a name may be, and the name never reaches a log."""
import logging
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app import logs
from gotobeds_app.engine.standing import you

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
SENTINEL = "Quillfeather"


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


def name(client: TestClient, save_id: int, after: int, who: str, gender: str = "they"):
    return client.post(f"/api/saves/{save_id}/commands", headers=W,
                       json={"after": after, "kind": "name", "payload": {"name": who, "gender": gender}})


def test_a_new_save_waits_to_be_named_and_says_what_a_name_may_be(make_client: Maker):
    client, save_id = start(make_client)
    you = client.get(f"/api/saves/{save_id}/state").json()["you"]
    assert you == {"name": None, "gender": None, "genders": ["she", "he", "they"], "name_max": 24}


def test_naming_is_a_command_that_replays(make_client: Maker):
    client, save_id = start(make_client)
    done = name(client, save_id, 0, "Ysolde Åsa", "she")
    assert done.status_code == 200
    assert done.json()["state"]["you"]["name"] == "Ysolde Åsa" and done.json()["state"]["commands"] == 1
    again = client.get(f"/api/saves/{save_id}/state").json()  # replayed from the stored log
    assert (again["you"]["name"], again["you"]["gender"], again["commands"]) == ("Ysolde Åsa", "she", 1)


@pytest.mark.parametrize(("who", "gender", "code"), [
    ("", "she", "bad_name"), ("x" * 25, "she", "bad_name"), ("<b>", "she", "bad_name"), ("  ", "he", "bad_name"),
    ("Ysolde", "xe", "bad_gender")])
def test_a_bad_name_is_refused_and_nothing_is_stored(make_client: Maker, who: str, gender: str, code: str):
    client, save_id = start(make_client)
    refused = name(client, save_id, 0, who, gender)
    assert (refused.status_code, refused.json()["error"]) == (422, code)
    state = client.get(f"/api/saves/{save_id}/state").json()
    assert (state["commands"], state["you"]["name"]) == (0, None)
    assert name(client, save_id, 0, "Ysolde").status_code == 200  # the save is still free to be named


def test_a_refused_name_says_what_a_name_may_have(make_client: Maker, monkeypatch: pytest.MonkeyPatch):
    client, save_id = start(make_client)
    refused = name(client, save_id, 0, "Ebba & Co")
    assert refused.json() == {"error": "bad_name", "line": None, "allows": ["spaces", "apostrophes", "hyphens", "full stops"]}
    monkeypatch.setattr(you, "JOINERS", {" ": "spaces", "_": "underscores"})  # the answer is read from the rule itself
    assert name(client, save_id, 0, "Ebba & Co").json()["allows"] == ["spaces", "underscores"]
    assert name(client, save_id, 0, "Ebba_Co").status_code == 200
    assert client.post(f"/api/saves/{save_id}/commands", headers=W,
                       json={"after": 1, "kind": "name", "payload": {"name": "x", "gender": "she"}}).json() == {"error": "not_at_start"}


def test_only_a_bad_name_carries_the_allowed_marks(make_client: Maker):
    client, save_id = start(make_client)
    assert "allows" not in name(client, save_id, 0, "Ysolde", "xe").json()


def test_a_save_is_named_once(make_client: Maker):
    client, save_id = start(make_client)
    name(client, save_id, 0, "Ysolde")
    assert name(client, save_id, 1, "Other").json() == {"error": "not_at_start"}


def test_a_nameless_payload_is_a_bad_payload(make_client: Maker):
    client, save_id = start(make_client)
    sent = client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": 0, "kind": "name", "payload": {"name": "A"}})
    assert (sent.status_code, sent.json()) == (422, {"error": "bad_payload"})


def test_the_name_is_in_no_log_line(make_client: Maker, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture):
    logs.setup({"LOG_LEVEL": "debug"})
    caplog.set_level(logging.DEBUG)
    client, save_id = start(make_client)
    name(client, save_id, 0, SENTINEL + "<")  # refused
    name(client, save_id, 5, SENTINEL)  # stale
    assert name(client, save_id, 0, SENTINEL).status_code == 200
    client.get(f"/api/saves/{save_id}/state")
    seen = capsys.readouterr().out + "\n".join(f"{r.getMessage()} {getattr(r, 'fields', '')}" for r in caplog.records)
    assert "event=save.appended" in seen  # control: the lines a named save writes were there to look through
    assert SENTINEL not in seen and SENTINEL.lower() not in seen.lower()
