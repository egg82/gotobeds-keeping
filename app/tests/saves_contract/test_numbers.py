"""Saves contract: a save's number is per account, from 1, given once and never again; a join renumbers what moves."""
import psycopg
import pytest

from tests.accounts_contract.test_join import with_saves
from tests.saves_contract.world import World, cmd


def numbers(world: World, account: int) -> list[int]:
    return [i.number for i in world.saves.list(account)]


def test_numbers_count_from_one_per_account(world: World):
    a = world.accounts.create().account_id
    b = world.accounts.create().account_id
    for _ in range(3):
        world.saves.create(a)
    world.saves.create(b)
    assert (numbers(world, a), numbers(world, b)) == ([1, 2, 3], [1])


def test_a_deleted_saves_number_is_not_given_again(world: World):
    a = world.accounts.create().account_id
    ids = [world.saves.create(a).save_id for _ in range(3)]
    world.saves.delete(a, ids[2])
    assert world.saves.create(a).number == 4
    world.saves.delete(a, ids[0])
    assert numbers(world, a) == [2, 4]


def test_a_number_is_the_same_in_list_and_load_and_after_appends(world: World):
    a = world.accounts.create().account_id
    world.saves.create(a)
    second = world.saves.create(a)
    info = world.saves.append(a, second.save_id, 0, [cmd("x")])
    assert info.number == world.saves.load(a, second.save_id).info.number == 2


def test_a_join_numbers_the_saves_that_move_after_the_code_accounts_own_in_their_old_order(world: World):
    _, host, _ = with_saves(world, 2, "host")
    token, guest, guest_ids = with_saves(world, 3, "guest")
    world.saves.delete(guest, guest_ids[0])
    world.accounts.join(token, world.accounts.code(host).code)
    listed = world.saves.list(host)
    assert [i.number for i in listed] == [1, 2, 3, 4]
    assert [i.save_id for i in listed[2:]] == guest_ids[1:]
    assert world.saves.create(host).number == 5


def test_a_save_a_build_older_than_the_numbers_wrote_is_numbered_when_read(world: World):
    if world.url is None:
        pytest.skip("the legacy row is a database row")
    a = world.accounts.create().account_id
    first = world.saves.create(a)
    with psycopg.connect(world.url) as conn:
        conn.execute("update saves set number = null where id = %s", (first.save_id,))
        conn.execute("insert into saves (account_id, seed, created_at, updated_at, commands, release) "
                     "select account_id, 1, created_at, updated_at, 0, 0 from saves where id = %s", (first.save_id,))
    assert numbers(world, a) == [2, 3]
    assert world.saves.create(a).number == 4
