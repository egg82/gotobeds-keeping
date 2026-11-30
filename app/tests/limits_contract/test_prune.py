"""The prune that create runs: what it removes (old, unused accounts) and what it never does."""
from gotobeds_app.accounts.interface import PRUNE_AFTER_S, PRUNE_BATCH, BadCode
from tests.saves_contract.world import World, cmd

import pytest

DAY = 86400


def test_an_account_unused_for_longer_than_the_prune_age_goes_when_the_next_account_is_made(pgw: World):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S + 60)
    fresh = pgw.accounts.create()
    assert pgw.accounts.who(old.token) is None
    assert pgw.accounts.who(fresh.token) == fresh.account_id


def test_an_account_younger_than_the_prune_age_stays(pgw: World):
    young = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S - 60)
    pgw.accounts.create()
    assert pgw.accounts.who(young.token) == young.account_id


def test_nothing_prunes_until_an_account_is_made(pgw: World):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S * 3)
    assert pgw.accounts.who(old.token) == old.account_id
    pgw.accounts.code(old.account_id)
    assert pgw.accounts.who(old.token) == old.account_id


def test_an_account_with_a_save_is_never_pruned_however_old(pgw: World):
    kept = pgw.accounts.create()
    save = pgw.saves.create(kept.account_id).save_id
    pgw.saves.append(kept.account_id, save, 0, [cmd("go")])
    bare = pgw.accounts.create()
    for _ in range(3):
        pgw.clock.advance(PRUNE_AFTER_S * 2)
        pgw.accounts.create()
    assert pgw.accounts.who(bare.token) is None
    assert pgw.accounts.who(kept.token) == kept.account_id
    assert [i.save_id for i in pgw.saves.list(kept.account_id)] == [save]
    assert pgw.saves.load(kept.account_id, save).commands


def test_an_account_whose_saves_were_all_deleted_is_unused_again(pgw: World):
    a = pgw.accounts.create()
    save = pgw.saves.create(a.account_id).save_id
    pgw.saves.delete(a.account_id, save)
    pgw.clock.advance(PRUNE_AFTER_S + 60)
    pgw.accounts.create()
    assert pgw.accounts.who(a.token) is None


def test_a_prune_removes_at_most_one_batch_per_create_and_the_rest_wait_for_the_next(pgw: World):
    old = [pgw.accounts.create() for _ in range(PRUNE_BATCH + 50)]
    pgw.clock.advance(PRUNE_AFTER_S + 60)
    pgw.accounts.create()
    gone = [o for o in old if pgw.accounts.who(o.token) is None]
    assert len(gone) == PRUNE_BATCH
    pgw.accounts.create()
    assert all(pgw.accounts.who(o.token) is None for o in old)


def test_a_pruned_accounts_code_no_longer_works(pgw: World):
    old = pgw.accounts.create()
    code = pgw.accounts.code(old.account_id).code
    pgw.clock.advance(PRUNE_AFTER_S + 60)
    pgw.accounts.create()
    with pytest.raises(BadCode):
        pgw.accounts.join(None, code)


def test_an_old_account_holding_a_live_code_is_not_pruned_and_its_code_still_joins(pgw: World):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S + 60)
    code = pgw.accounts.code(old.account_id).code
    pgw.accounts.create()
    assert pgw.accounts.who(old.token) == old.account_id
    assert pgw.accounts.join(None, code).account_id == old.account_id


def test_an_old_account_with_a_freshly_made_session_is_not_pruned(pgw: World):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S - 60)
    fresh = pgw.accounts.join(None, pgw.accounts.code(old.account_id).code)
    assert fresh.token is not None
    pgw.clock.advance(120)
    pgw.accounts.create()
    assert pgw.accounts.who(fresh.token) == old.account_id
