"""Accounts contract: sessions, and the transfer code's format, lifetime and single use."""
import re
from collections.abc import Callable

import pytest

from gotobeds_app.accounts.interface import CODE_TTL_S, CODES_PER_ACCOUNT, BadCode
from tests.saves_contract.world import World


def test_a_session_token_names_its_account_and_an_unknown_one_names_none(world: World):
    made = [world.accounts.create() for _ in range(5)]
    assert len({m.account_id for m in made}) == 5
    assert len({m.token for m in made}) == 5
    for m in made:
        assert world.accounts.who(m.token) == m.account_id
        assert len(m.token) >= 22
    assert world.accounts.who("not-a-token") is None
    assert world.accounts.who(made[0].token[:-1] + ("A" if made[0].token[-1] != "A" else "B")) is None


def test_a_code_is_eight_characters_in_two_groups_and_lives_ten_minutes(world: World):
    a = world.accounts.create().account_id
    codes = [world.accounts.code(a) for _ in range(CODES_PER_ACCOUNT)]
    assert all(re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", c.code) for c in codes)
    assert all(c.expires_in_s == CODE_TTL_S == 600 for c in codes)
    assert len({c.code for c in codes}) > 1


def test_a_code_works_just_inside_its_ttl(world: World):
    host = world.accounts.create().account_id
    code = world.accounts.code(host).code
    world.clock.advance(CODE_TTL_S - 5)
    assert world.accounts.join(None, code).account_id == host


def test_a_code_is_dead_just_after_its_ttl(world: World):
    host = world.accounts.create().account_id
    code = world.accounts.code(host).code
    world.clock.advance(CODE_TTL_S + 5)
    with pytest.raises(BadCode):
        world.accounts.join(None, code)


def test_a_new_code_kills_the_accounts_earlier_one_but_not_another_accounts(world: World):
    a, b = world.accounts.create().account_id, world.accounts.create().account_id
    old, other = world.accounts.code(a), world.accounts.code(b)
    new = world.accounts.code(a)
    with pytest.raises(BadCode):
        world.accounts.join(None, old.code)
    assert world.accounts.join(None, new.code).account_id == a
    assert world.accounts.join(None, other.code).account_id == b


def test_a_code_is_single_use(world: World):
    a = world.accounts.create().account_id
    code = world.accounts.code(a).code
    assert world.accounts.join(None, code).account_id == a
    with pytest.raises(BadCode):
        world.accounts.join(None, code)


TYPINGS: dict[str, Callable[[str], str]] = {
    "lower": lambda c: c.lower(),
    "no dash": lambda c: c.replace("-", ""),
    "space for dash": lambda c: c.replace("-", " ").lower(),
    "padded": lambda c: f"  {c.replace('-', ' - ')} ",
}


@pytest.mark.parametrize("how", list(TYPINGS))
def test_matching_ignores_case_spaces_and_the_dash(world: World, how: str):
    a = world.accounts.create().account_id
    shown = world.accounts.code(a).code
    assert world.accounts.join(None, TYPINGS[how](shown)).account_id == a


def test_unknown_expired_and_used_codes_all_fail_the_same_way(world: World):
    a = world.accounts.create().account_id
    used = world.accounts.code(a).code
    world.accounts.join(None, used)
    expired = world.accounts.code(a).code
    world.clock.advance(CODE_TTL_S + 60)
    failures: list[BadCode] = []
    for code in ("ZZZZ-ZZZZ", "", used, expired):
        with pytest.raises(BadCode) as err:
            world.accounts.join(None, code)
        failures.append(err.value)
    assert {type(f) for f in failures} == {BadCode}
    assert len({str(f) for f in failures}) == 1
    assert len({f.args for f in failures}) == 1
