"""The prune's exact edges as the interface promises them: ages are strict, lowest id goes first, a refusal deletes nothing."""
import pytest

from gotobeds_app.accounts.interface import CODE_TTL_S, PRUNE_AFTER_S, PRUNE_BATCH, RateLimited
from tests.limits_contract.helpers import CREATE, fill
from tests.saves_contract.world import World


@pytest.mark.parametrize("extra,pruned", [(0, False), (1, True)])
def test_an_account_exactly_the_prune_age_old_is_not_unused_and_one_second_older_is(pgw: World, extra: int, pruned: bool):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S + extra)
    pgw.accounts.create()
    assert (pgw.accounts.who(old.token) is None) is pruned


EXPIRED_NOW = pytest.mark.xfail(strict=True, reason="W2-C5: a code that expired in the last week still spares its account")


@pytest.mark.parametrize("age,pruned", [(CODE_TTL_S - 1, False), pytest.param(CODE_TTL_S, True, marks=EXPIRED_NOW)])
def test_an_old_account_is_spared_while_its_code_is_live_and_pruned_once_it_has_expired(pgw: World, age: int, pruned: bool):
    old = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S + 1)
    pgw.accounts.code(old.account_id)
    pgw.clock.advance(age)
    pgw.accounts.create()
    assert (pgw.accounts.who(old.token) is None) is pruned


def test_a_prune_deletes_the_lowest_ids_first_and_the_rest_wait(pgw: World):
    old = sorted((pgw.accounts.create() for _ in range(PRUNE_BATCH + 25)), key=lambda a: a.account_id)
    pgw.clock.advance(PRUNE_AFTER_S + 1)
    pgw.accounts.create()
    gone = [pgw.accounts.who(a.token) is None for a in old]
    assert gone == [True] * PRUNE_BATCH + [False] * 25
    pgw.accounts.create()
    assert all(pgw.accounts.who(a.token) is None for a in old)


def test_a_refused_create_deletes_nothing(pgw: World):
    stale = pgw.accounts.create()
    pgw.clock.advance(PRUNE_AFTER_S - 30)
    fill(pgw.accounts, CREATE, "198.51.100.7")
    pgw.clock.advance(60)  # the stale account is now unused
    with pytest.raises(RateLimited):
        pgw.accounts.create("198.51.100.7")
    assert pgw.accounts.who(stale.token) == stale.account_id
    pgw.accounts.create()
    assert pgw.accounts.who(stale.token) is None
