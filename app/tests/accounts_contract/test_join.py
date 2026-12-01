"""Accounts contract: joining moves live saves between accounts without losing or duplicating any."""
import pytest

from gotobeds_app.accounts.interface import BadCode, JoinRefused
from gotobeds_app.saves.interface import MAX_SAVES, NotFound
from tests.saves_contract.world import World, cmd


def with_saves(world: World, count: int, tag: str) -> tuple[str, int, list[int]]:
    made = world.accounts.create()
    ids = [world.saves.create(made.account_id).save_id for _ in range(count)]
    for i in ids:
        world.saves.append(made.account_id, i, 0, [cmd(tag, save=i)])
    return made.token, made.account_id, ids


def test_join_moves_the_browsers_saves_keeping_their_ids_and_contents(world: World):
    _, host, host_ids = with_saves(world, 1, "host")
    token, guest, guest_ids = with_saves(world, 2, "guest")
    before = {i: world.saves.load(guest, i) for i in guest_ids}
    joined = world.accounts.join(token, world.accounts.code(host).code)
    assert (joined.account_id, joined.moved, joined.token) == (host, 2, None)
    assert world.accounts.who(token) == host
    assert sorted(i.save_id for i in world.saves.list(host)) == sorted(host_ids + guest_ids)
    assert world.saves.list(guest) == []
    for i, was in before.items():
        now = world.saves.load(host, i)
        assert (now.info.save_id, now.seed, now.commands) == (was.info.save_id, was.seed, was.commands)
        with pytest.raises(NotFound):
            world.saves.load(guest, i)


def test_only_live_saves_move(world: World):
    _, host, _ = with_saves(world, 0, "host")
    token, guest, ids = with_saves(world, 3, "guest")
    world.saves.delete(guest, ids[0])
    assert world.accounts.join(token, world.accounts.code(host).code).moved == 2
    assert len(world.saves.list(host)) == 2


def test_a_browser_with_no_session_gets_a_working_token_and_moves_nothing(world: World):
    _, host, ids = with_saves(world, 2, "host")
    joined = world.accounts.join(None, world.accounts.code(host).code)
    assert joined.account_id == host and joined.moved == 0
    assert joined.token is not None and world.accounts.who(joined.token) == host
    assert [i.save_id for i in world.saves.list(host)] == ids


def test_joining_your_own_account_moves_nothing_and_uses_the_code(world: World):
    token, own, ids = with_saves(world, 2, "own")
    code = world.accounts.code(own).code
    joined = world.accounts.join(token, code)
    assert (joined.account_id, joined.moved, joined.token) == (own, 0, None)
    assert [i.save_id for i in world.saves.list(own)] == ids
    assert world.accounts.who(token) == own
    with pytest.raises(BadCode):
        world.accounts.join(token, code)


def test_a_join_that_fits_the_cap_exactly_goes_through(world: World):
    _, host, _ = with_saves(world, 2, "host")
    token, _, _ = with_saves(world, MAX_SAVES - 2, "guest")
    assert world.accounts.join(token, world.accounts.code(host).code).moved == MAX_SAVES - 2
    assert len(world.saves.list(host)) == MAX_SAVES


def test_a_join_past_the_cap_is_refused_and_changes_nothing(world: World):
    _, host, host_ids = with_saves(world, 3, "host")
    token, guest, guest_ids = with_saves(world, 3, "guest")
    code = world.accounts.code(host).code
    with pytest.raises(JoinRefused):
        world.accounts.join(token, code)
    assert [i.save_id for i in world.saves.list(host)] == host_ids
    assert [i.save_id for i in world.saves.list(guest)] == guest_ids
    assert world.accounts.who(token) == guest
    world.saves.delete(guest, guest_ids[0])
    assert world.accounts.join(token, code).moved == 2


def test_a_bad_code_changes_nothing(world: World):
    token, guest, ids = with_saves(world, 2, "guest")
    with pytest.raises(BadCode):
        world.accounts.join(token, "ZZZZ-ZZZZ")
    assert world.accounts.who(token) == guest
    assert [i.save_id for i in world.saves.list(guest)] == ids
