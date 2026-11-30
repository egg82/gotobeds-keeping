"""Every pod shares one count: simultaneous tries by one client never get past the limit."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from gotobeds_app.accounts.interface import RateLimited
from tests.limits_contract.helpers import KINDS, Kind
from tests.saves_contract.world import World

THREADS = 30


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_simultaneous_tries_by_one_client_pass_exactly_the_limit(pgw: World, kind: Kind):
    start = Barrier(THREADS)

    def go(_: int) -> bool:
        start.wait()
        try:
            kind.act(pgw.accounts, "198.51.100.7")
        except RateLimited:
            return False
        return True

    with ThreadPoolExecutor(THREADS) as pool:
        passed = list(pool.map(go, range(THREADS)))
    assert passed.count(True) == kind.n
