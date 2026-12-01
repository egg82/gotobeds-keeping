"""Save numbers over HTTP: stable, per account, never reused, renumbered on a join."""
import pytest

from tests.front_contract.browsers import W, Maker, code_of, ids, join, new_save, numbers, with_saves


def test_numbers_count_up_from_one_in_the_order_saves_are_made(make_client: Maker):
    browser = with_saves(make_client, 3)
    assert numbers(browser) == [1, 2, 3]


def test_a_number_does_not_change_when_an_earlier_save_is_deleted(make_client: Maker):
    browser = with_saves(make_client, 3)
    first, second, third = ids(browser)
    assert browser.delete(f"/api/saves/{first}", headers=W).status_code == 204
    assert numbers(browser) == [2, 3]
    assert browser.get(f"/api/saves/{second}").json()["number"] == 2
    assert browser.get(f"/api/saves/{third}").json()["number"] == 3


def test_a_deleted_middle_number_is_not_reused(make_client: Maker):
    browser = with_saves(make_client, 3)
    assert browser.delete(f"/api/saves/{ids(browser)[1]}", headers=W).status_code == 204
    assert new_save(browser)["number"] == 4
    assert numbers(browser) == [1, 3, 4]


def test_a_deleted_highest_number_is_not_reused(make_client: Maker):
    browser = with_saves(make_client, 3)
    assert browser.delete(f"/api/saves/{ids(browser)[2]}", headers=W).status_code == 204
    assert new_save(browser)["number"] == 4


def test_numbers_are_counted_per_account(make_client: Maker):
    one = with_saves(make_client, 3)
    two = with_saves(make_client, 1)
    assert numbers(one) == [1, 2, 3]
    assert numbers(two) == [1]
    assert new_save(two)["number"] == 2


def test_a_join_numbers_the_moved_saves_after_the_codes_account_in_their_old_order(make_client: Maker):
    there = with_saves(make_client, 2)
    here = with_saves(make_client, 3)
    here_ids = ids(here)
    assert join(here, code_of(there)).json() == {"moved": 3}
    assert numbers(here) == [1, 2, 3, 4, 5]
    assert numbers(there) == [1, 2, 3, 4, 5]
    assert ids(there)[2:] == here_ids
    assert ids(here) == ids(there)


def test_a_join_continues_past_a_number_the_codes_account_deleted(make_client: Maker):
    there = with_saves(make_client, 3)
    assert there.delete(f"/api/saves/{ids(there)[2]}", headers=W).status_code == 204
    here = with_saves(make_client, 2)
    assert join(here, code_of(there)).json() == {"moved": 2}
    assert numbers(there) == [1, 2, 4, 5]


def test_moved_saves_keep_their_order_when_the_joiners_numbers_had_a_gap(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 3)
    first, second, third = ids(here)
    assert here.delete(f"/api/saves/{first}", headers=W).status_code == 204
    assert join(here, code_of(there)).json() == {"moved": 2}
    assert ids(there) == [ids(there)[0], second, third]
    assert numbers(there) == [1, 2, 3]


def test_a_save_made_after_a_join_takes_the_next_number(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 2)
    assert join(here, code_of(there)).status_code == 200
    assert new_save(here)["number"] == 4


@pytest.mark.xfail(strict=True, reason="defect: db/saves.py of_account orders by created_at, id; saves/interface.py "
                   "list() promises oldest first (by `number`), so moved older saves list before the account's own")
def test_the_list_is_in_number_order_even_when_the_moved_saves_are_older(make_client: Maker):
    here = with_saves(make_client, 2)
    there = with_saves(make_client, 2)  # made after, so these are the newer saves by the clock
    older = ids(here)
    assert join(here, code_of(there)).json() == {"moved": 2}
    assert numbers(here) == [1, 2, 3, 4]
    assert ids(here)[2:] == older
