"""Introducing the shop over HTTP: a save signed with the switch on carries its greyed controls and steps in the state,
`introduce` marks one done, `introduce_shop` turns the switch."""
from collections.abc import Callable

from fastapi.testclient import TestClient

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_a_save_signed_with_the_switch_on_greys_the_bar_and_each_command_moves_it(make_client: Maker):
    client = make_client(1)
    save_id = client.post("/api/saves", headers=W).json()["save_id"]
    signed = send(client, save_id, 0, "name", {"name": "Tester", "gender": "she", "introduce": True}).json()["state"]
    intro = signed["introductions"]
    assert intro["on"] is True and intro["step"] is None  # Bryony is at the counter
    assert [g["points_at"] for g in intro["greyed"]] == ["to_back_room", "open_grimoire", "open_calendar", "open_window", "end_slot"]
    assert all(g["line"] for g in intro["greyed"])
    tapped = send(client, save_id, 1, "introduce", {"intro": "calendar"}).json()["state"]
    assert "open_calendar" not in [g["points_at"] for g in tapped["introductions"]["greyed"]]
    assert (tapped["day"], tapped["slot"], tapped["hours_left"]) == (signed["day"], signed["slot"], signed["hours_left"])
    assert send(client, save_id, 2, "introduce", {"intro": "calendar"}).json() == {"error": "already_introduced"}
    off = send(client, save_id, 2, "introduce_shop", {"on": False}).json()["state"]["introductions"]
    assert off == {"on": False, "step": None, "greyed": [], "tidy": None}
