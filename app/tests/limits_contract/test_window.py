"""Each limit's count and window at their edges, and what Retry-After says (service level, on a stepped clock)."""
import pytest

from gotobeds_app.accounts.interface import RateLimited
from tests.limits_contract.helpers import KINDS, Kind, fill
from tests.saves_contract.world import World

C = "198.51.100.7"


def refused(w: World, kind: Kind, client: str = C) -> RateLimited:
    with pytest.raises(RateLimited) as err:
        kind.act(w.accounts, client)
    return err.value


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_the_nth_try_passes_and_the_next_is_refused_naming_its_kind_and_the_whole_window(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C, kind.n - 1)
    kind.act(pgw.accounts, C)
    err = refused(pgw, kind)
    assert (err.scope, err.retry_after_s) == (kind.name, kind.window)


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_a_try_exactly_the_window_old_no_longer_counts_and_one_second_younger_still_does(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C)
    pgw.clock.advance(kind.window - 1)
    err = refused(pgw, kind)
    assert err.retry_after_s == 1
    pgw.clock.advance(1)
    kind.act(pgw.accounts, C)


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_only_tries_in_the_window_count_and_retry_after_waits_for_the_oldest(pgw: World, kind: Kind):
    kind.act(pgw.accounts, C)
    pgw.clock.advance(100)
    fill(pgw.accounts, kind, C, kind.n - 1)
    pgw.clock.advance(2900)
    assert refused(pgw, kind).retry_after_s == kind.window - 3000
    pgw.clock.advance(kind.window - 3000)  # the first try is exactly a window old; the other nine are 100 s younger
    kind.act(pgw.accounts, C)
    assert refused(pgw, kind).retry_after_s == 100


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_retry_after_is_whole_seconds_rounded_up_and_never_zero(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C)
    pgw.clock.advance(0.5)
    assert refused(pgw, kind).retry_after_s == kind.window
    pgw.clock.advance(kind.window - 1)  # 0.5 s left
    assert refused(pgw, kind).retry_after_s == 1


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_waiting_exactly_retry_after_is_enough_and_one_second_less_is_not(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C)
    pgw.clock.advance(1234)
    wait = refused(pgw, kind).retry_after_s
    assert wait == kind.window - 1234
    pgw.clock.advance(wait - 1)
    refused(pgw, kind)
    pgw.clock.advance(1)
    kind.act(pgw.accounts, C)


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_refused_calls_count_nothing_so_they_neither_extend_the_wait_nor_fill_the_next_window(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C)
    pgw.clock.advance(3000)
    for i in range(5):
        assert refused(pgw, kind).retry_after_s == kind.window - 3000 - i
        pgw.clock.advance(1)
    pgw.clock.advance(kind.window - 3005)
    fill(pgw.accounts, kind, C, kind.n)  # a full window of tries is free again, so none of the refusals counted
    refused(pgw, kind)
