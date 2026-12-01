"""Accounts contract: a join preview makes join's checks and changes nothing, and counts as a code guess."""
import pytest

from gotobeds_app.accounts.interface import GUESSES_PER_CLIENT, BadCode, JoinRefused, RateLimited
from gotobeds_app.saves.interface import MAX_SAVES
from tests.accounts_contract.test_join import with_saves
from tests.saves_contract.world import World

C = "198.51.100.9"


def test_a_preview_names_both_accounts_and_leaves_the_code_working(world: World):
    _, host, _ = with_saves(world, 1, "host")
    token, guest, _ = with_saves(world, 2, "guest")
    code = world.accounts.code(host).code
    for _ in range(3):
        seen = world.accounts.preview(token, code)
        assert (seen.here, seen.there) == (guest, host)
    assert len(world.saves.list(guest)) == 2 and len(world.saves.list(host)) == 1
    assert world.accounts.who(token) == guest
    assert world.accounts.join(token, code).moved == 2


def test_a_preview_without_a_session_has_no_account_here_and_makes_none(world: World):
    _, host, _ = with_saves(world, 1, "host")
    seen = world.accounts.preview(None, world.accounts.code(host).code)
    assert (seen.here, seen.there) == (None, host)


def test_a_preview_from_inside_the_code_account_names_it_twice(world: World):
    token, host, _ = with_saves(world, 1, "host")
    seen = world.accounts.preview(token, world.accounts.code(host).code)
    assert seen.here == seen.there == host


@pytest.mark.parametrize("typed", ["ZZZZ-ZZZZ", "nonsense", ""])
def test_a_preview_of_a_wrong_code_is_bad_code_like_a_join(world: World, typed: str):
    token, _, _ = with_saves(world, 1, "guest")
    with pytest.raises(BadCode):
        world.accounts.preview(token, typed)
    with pytest.raises(BadCode):
        world.accounts.join(token, typed)


def test_a_preview_of_an_expired_or_used_code_is_bad_code(world: World):
    _, host, _ = with_saves(world, 0, "host")
    stale = world.accounts.code(host).code
    world.clock.advance(601)
    with pytest.raises(BadCode):
        world.accounts.preview(None, stale)
    used = world.accounts.code(host).code
    world.accounts.join(None, used)
    with pytest.raises(BadCode):
        world.accounts.preview(None, used)


def test_a_preview_over_the_cap_is_refused_as_a_join_is_and_the_code_stays_unused(world: World):
    _, host, _ = with_saves(world, MAX_SAVES - 1, "host")
    token, _, _ = with_saves(world, 2, "guest")
    code = world.accounts.code(host).code
    with pytest.raises(JoinRefused):
        world.accounts.preview(token, code)
    with pytest.raises(JoinRefused):
        world.accounts.join(token, code)
    assert world.accounts.preview(None, code).there == host


def test_a_preview_right_at_the_cap_is_allowed(world: World):
    _, host, _ = with_saves(world, MAX_SAVES - 2, "host")
    token, _, _ = with_saves(world, 2, "guest")
    assert world.accounts.preview(token, world.accounts.code(host).code).there == host


def test_a_preview_counts_a_code_guess_so_it_cannot_test_codes_for_free(world: World):
    if world.url is None:
        pytest.skip("the fake keeps no tries")
    _, host, _ = with_saves(world, 0, "host")
    code = world.accounts.code(host).code
    for _ in range(GUESSES_PER_CLIENT):
        with pytest.raises(BadCode):
            world.accounts.preview(None, "ZZZZ-ZZZZ", C)
    with pytest.raises(RateLimited) as err:
        world.accounts.preview(None, code, C)
    assert err.value.scope == "code_guess"
    with pytest.raises(RateLimited):
        world.accounts.join(None, code, C)


def test_previews_and_joins_share_one_count(world: World):
    if world.url is None:
        pytest.skip("the fake keeps no tries")
    _, host, _ = with_saves(world, 0, "host")
    code = world.accounts.code(host).code
    for i in range(GUESSES_PER_CLIENT):
        with pytest.raises(BadCode):
            (world.accounts.preview if i % 2 else world.accounts.join)(None, "ZZZZ-ZZZZ", C)
    with pytest.raises(RateLimited):
        world.accounts.preview(None, code, C)
