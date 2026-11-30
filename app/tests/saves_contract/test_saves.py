"""Saves contract: making, listing, loading and deleting (interface.py docstrings)."""
import pytest

from gotobeds_app.saves.interface import MAX_SAVES, NotFound, TooManySaves
from tests.saves_contract.world import World, cmd


def test_create_makes_an_empty_save_stamped_by_the_injected_clock(world: World):
    info = world.saves.create(world.accounts.create().account_id)
    assert info.commands == 0
    assert info.created_at == world.clock()
    assert info.updated_at == info.created_at


def test_ids_are_unique_across_accounts(world: World):
    accounts = [world.accounts.create().account_id for _ in range(3)]
    ids = [world.saves.create(a).save_id for a in accounts for _ in range(3)]
    assert len(set(ids)) == len(ids)


def test_list_is_the_accounts_own_saves_oldest_first(world: World):
    a, b = world.accounts.create().account_id, world.accounts.create().account_id
    first = world.saves.create(a)
    world.saves.create(b)
    world.clock.advance(5)
    second = world.saves.create(a)
    third = world.saves.create(a)
    assert [i.save_id for i in world.saves.list(a)] == [first.save_id, second.save_id, third.save_id]
    assert len(world.saves.list(b)) == 1


def test_list_shows_the_same_info_create_and_append_returned(world: World):
    a = world.accounts.create().account_id
    made = world.saves.create(a)
    world.clock.advance(60)
    grown = world.saves.append(a, made.save_id, 0, [cmd("x")])
    assert world.saves.list(a) == [grown]
    assert grown.created_at == made.created_at
    assert grown.updated_at == world.clock()


def test_the_cap_refuses_a_sixth_save_and_deleting_frees_a_place(world: World):
    a = world.accounts.create().account_id
    made = [world.saves.create(a) for _ in range(MAX_SAVES)]
    with pytest.raises(TooManySaves):
        world.saves.create(a)
    assert len(world.saves.list(a)) == MAX_SAVES
    world.saves.delete(a, made[2].save_id)
    world.saves.create(a)
    assert len(world.saves.list(a)) == MAX_SAVES


def test_the_cap_is_per_account(world: World):
    a, b = world.accounts.create().account_id, world.accounts.create().account_id
    for _ in range(MAX_SAVES):
        world.saves.create(a)
    assert world.saves.create(b).commands == 0


def test_seed_is_chosen_by_the_store_in_range_and_stable(world: World):
    a = world.accounts.create().account_id
    ids = [world.saves.create(a).save_id for _ in range(MAX_SAVES)]
    seeds = [world.saves.load(a, i).seed for i in ids]
    assert all(0 <= s < 2**63 for s in seeds)
    assert len(set(seeds)) > 1
    assert [world.saves.load(a, i).seed for i in ids] == seeds


def test_load_returns_the_whole_save_with_commands_in_order_and_payloads_intact(world: World):
    a = world.accounts.create().account_id
    made = world.saves.create(a)
    odd = cmd("brew", items=[1, 2.5, "x"], nested={"k": None, "t": True}, text="café ☃")
    world.saves.append(a, made.save_id, 0, [cmd("one"), odd])
    world.saves.append(a, made.save_id, 2, [cmd("three")])
    loaded = world.saves.load(a, made.save_id)
    assert loaded.info.save_id == made.save_id
    assert loaded.info.commands == 3
    assert [c.kind for c in loaded.commands] == ["one", "brew", "three"]
    assert loaded.commands[1] == odd


def test_another_accounts_save_is_not_found_for_every_method_and_is_untouched(world: World):
    owner, other = world.accounts.create().account_id, world.accounts.create().account_id
    mine = world.saves.create(owner)
    world.saves.append(owner, mine.save_id, 0, [cmd("keep")])
    with pytest.raises(NotFound):
        world.saves.load(other, mine.save_id)
    with pytest.raises(NotFound):
        world.saves.append(other, mine.save_id, 1, [cmd("intruder")])
    with pytest.raises(NotFound):
        world.saves.delete(other, mine.save_id)
    assert [c.kind for c in world.saves.load(owner, mine.save_id).commands] == ["keep"]
    assert world.saves.list(other) == []


def test_an_id_that_was_never_made_is_not_found(world: World):
    a = world.accounts.create().account_id
    world.saves.create(a)
    for call in (lambda: world.saves.load(a, 987654321), lambda: world.saves.delete(a, 987654321),
                 lambda: world.saves.append(a, 987654321, 0, [cmd()])):
        with pytest.raises(NotFound):
            call()


def test_a_deleted_save_is_gone_for_every_method(world: World):
    a = world.accounts.create().account_id
    gone, kept = world.saves.create(a), world.saves.create(a)
    world.saves.delete(a, gone.save_id)
    with pytest.raises(NotFound):
        world.saves.load(a, gone.save_id)
    with pytest.raises(NotFound):
        world.saves.append(a, gone.save_id, 0, [cmd()])
    with pytest.raises(NotFound):
        world.saves.delete(a, gone.save_id)
    assert [i.save_id for i in world.saves.list(a)] == [kept.save_id]
