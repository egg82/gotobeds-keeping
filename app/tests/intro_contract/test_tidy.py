"""The first tidy tap on the shelves shows the shelves' step at once (docs/decisions/teaching.md, "Every mechanic is
pointed at once, the first time it is needed"): the state carries it as `tidy` from the first day, and the step is
done once told."""
import pytest
from fastapi.testclient import TestClient

from .test_http import W, Maker, send


def _signed(client: TestClient, introduce: bool) -> tuple[int, dict]:
    save_id = client.post("/api/saves", headers=W).json()["save_id"]
    state = send(client, save_id, 0, "name", {"name": "Tester", "gender": "she", "introduce": introduce}).json()["state"]
    return save_id, state


@pytest.mark.xfail(strict=True, reason="#753: the shelves' step waits for a quiet moment days in")
def test_the_shelves_step_is_there_for_the_first_tidy_tap_on_day_one_and_done_once_told(make_client: Maker):
    client = make_client(1)
    save_id, signed = _signed(client, True)
    assert signed["day"] == 1 and signed["introductions"]["step"] is None
    tidy = signed["introductions"]["tidy"]
    assert tidy["id"] == "shelves" and tidy["points_at"] == "open_shelves" and "pencil line" in tidy["line"]
    told = send(client, save_id, 1, "introduce", {"intro": "shelves"}).json()["state"]
    assert told["introductions"]["tidy"] is None
    assert send(client, save_id, 2, "introduce", {"intro": "shelves"}).json() == {"error": "already_introduced"}


@pytest.mark.xfail(strict=True, reason="#753: no `tidy` field yet")
def test_with_the_switch_off_there_is_nothing_to_tell(make_client: Maker):
    _, signed = _signed(make_client(1), False)
    assert signed["introductions"] == {"on": False, "step": None, "greyed": [], "tidy": None}
