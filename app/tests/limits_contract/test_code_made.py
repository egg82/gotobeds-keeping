"""Making transfer codes: one live code per account, and a limit per account on making them."""
import pytest

from gotobeds_app.accounts.interface import CODE_WINDOW_S, CODES_PER_ACCOUNT, BadCode, RateLimited
from tests.saves_contract.world import World


def test_a_new_code_ends_the_old_one(pgw: World):
    host = pgw.accounts.create().account_id
    old = pgw.accounts.code(host).code
    new = pgw.accounts.code(host).code
    with pytest.raises(BadCode):
        pgw.accounts.join(None, old)
    assert pgw.accounts.join(None, new).account_id == host


def test_the_next_code_past_the_limit_is_refused_and_the_live_code_still_works(pgw: World):
    host = pgw.accounts.create().account_id
    codes = [pgw.accounts.code(host).code for _ in range(CODES_PER_ACCOUNT)]
    with pytest.raises(RateLimited) as err:
        pgw.accounts.code(host)
    assert (err.value.scope, err.value.retry_after_s) == ("code_made", CODE_WINDOW_S)
    assert pgw.accounts.join(None, codes[-1]).account_id == host


def test_the_limit_is_per_account_and_the_window_ends(pgw: World):
    first = pgw.accounts.create().account_id
    second = pgw.accounts.create().account_id
    for _ in range(CODES_PER_ACCOUNT):
        pgw.accounts.code(first)
    assert pgw.accounts.code(second).expires_in_s == 600
    pgw.clock.advance(CODE_WINDOW_S)
    assert pgw.accounts.code(first).expires_in_s == 600
