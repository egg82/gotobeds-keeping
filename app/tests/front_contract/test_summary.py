"""The list's summary is the save's in-game date and nothing from the wall clock."""
from fastapi.testclient import TestClient

from tests.front_contract.browsers import Maker, advance, code_of, join, new_save, saves, with_saves

DATE_FIELDS = ("day", "weekday", "day_of_month", "month", "feast", "village_names")


def dated(state: dict[str, object]) -> dict[str, object]:
    """What a summary says of `state`, a save no ending has ended: its date, and no ending's title."""
    assert state["end_card"] is None
    return {**{k: state[k] for k in DATE_FIELDS}, "ended": None}


def summary_of(browser: TestClient, save_id: object) -> dict[str, object]:
    for s in browser.get("/api/saves").json()["saves"]:
        if s["save_id"] == save_id:
            summary: dict[str, object] = s["summary"]
            return summary
    raise AssertionError(f"save {save_id} is not listed")


def state_of(browser: TestClient, save_id: object) -> dict[str, object]:
    state: dict[str, object] = browser.get(f"/api/saves/{save_id}/state").json()
    return state


def test_the_summary_agrees_with_the_state_after_every_command(make_client: Maker):
    browser = make_client(1)
    save_id = new_save(browser)["save_id"]
    for after in range(10):
        state = state_of(browser, save_id)
        assert summary_of(browser, save_id) == dated(state)
        assert browser.get(f"/api/saves/{save_id}").json()["summary"] == summary_of(browser, save_id)
        advance(browser, save_id, after)
    assert state_of(browser, save_id)["day"] != 1  # the loop did move the calendar


def test_the_summary_carries_only_in_game_date_fields(make_client: Maker):
    browser = make_client(1)
    save_id = new_save(browser)["save_id"]
    advance(browser, save_id, 0)
    summary = summary_of(browser, save_id)
    assert set(summary) == {*DATE_FIELDS, "ended"}
    for key in summary:
        assert "year" not in key and "at" not in key.split("_") and "time" not in key


def test_the_summary_feast_names_the_day_s_feast_like_the_state(make_client: Maker):
    browser = make_client(1)
    save_id = new_save(browser)["save_id"]
    feast = browser.get(f"/api/saves/{save_id}").json()["summary"]["feast"]
    assert feast == state_of(browser, save_id)["feast"]
    assert set(feast or ()) == {"id", "name", "hour"}


def test_each_save_is_summarised_by_its_own_log(make_client: Maker):
    browser = with_saves(make_client, 2)
    first, second = (s["save_id"] for s in saves(browser))
    for after in range(4):
        advance(browser, first, after)
    assert state_of(browser, first)["day"] != state_of(browser, second)["day"]
    assert summary_of(browser, first)["day"] == state_of(browser, first)["day"]
    assert summary_of(browser, second)["day"] == state_of(browser, second)["day"] == 1


def test_a_moved_save_keeps_its_summary(make_client: Maker):
    there = with_saves(make_client, 1)
    here = make_client(1)
    save_id = new_save(here)["save_id"]
    for after in range(4):
        advance(here, save_id, after)
    before = summary_of(here, save_id)
    assert join(here, code_of(there)).status_code == 200
    assert summary_of(there, save_id) == before == dated(state_of(there, save_id))
