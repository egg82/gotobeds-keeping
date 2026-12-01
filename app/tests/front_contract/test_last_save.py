"""Deleting the last save is allowed and the account carries on."""
from tests.front_contract.browsers import W, Maker, code_of, ids, new_save, numbers, saves, with_saves


def test_the_last_save_can_be_deleted_and_the_list_is_empty(make_client: Maker):
    browser = with_saves(make_client, 1)
    assert browser.delete(f"/api/saves/{ids(browser)[0]}", headers=W).status_code == 204
    listed = browser.get("/api/saves")
    assert (listed.status_code, listed.json()) == (200, {"saves": [], "max_saves": 5})


def test_the_account_and_session_carry_on_after_the_last_save_goes(make_client: Maker):
    browser = with_saves(make_client, 1)
    browser.delete(f"/api/saves/{ids(browser)[0]}", headers=W)
    assert browser.get("/api/me").json() == {"account": True}
    assert browser.post("/api/transfer-code", headers=W).status_code == 200


def test_a_save_made_after_the_last_one_went_gets_the_next_number_in_the_same_account(make_client: Maker):
    browser = with_saves(make_client, 2)
    for save_id in ids(browser):
        assert browser.delete(f"/api/saves/{save_id}", headers=W).status_code == 204
    assert saves(browser) == []
    assert new_save(browser)["number"] == 3
    assert numbers(browser) == [3]


def test_an_account_with_no_saves_can_still_be_joined_and_receive_saves(make_client: Maker):
    there = with_saves(make_client, 1)
    there.delete(f"/api/saves/{ids(there)[0]}", headers=W)
    here = with_saves(make_client, 2)
    assert here.post("/api/join", json={"code": code_of(there)}, headers=W).json() == {"moved": 2}
    assert numbers(there) == [2, 3]


def test_deleting_someone_elses_save_is_a_404_and_changes_nothing(make_client: Maker):
    mine = with_saves(make_client, 1)
    other = with_saves(make_client, 1)
    answer = mine.delete(f"/api/saves/{ids(other)[0]}", headers=W)
    assert (answer.status_code, answer.json()) == (404, {"error": "not_found"})
    assert len(saves(other)) == 1
