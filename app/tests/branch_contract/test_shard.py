"""The sweep's shards (`sim/sweep/shard.py`): each run's invariants are checked in exactly one shard, every run is played in
all of them, and a shard goes red on a violation in a run it owns and stays quiet on one it does not."""
from collections.abc import Iterator
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlotPreview, State, World, preview_end_slot
from gotobeds_app.sim import play
from gotobeds_app.sim.sweep.shard import Shard, parse, use
from tests.sim_contract.lib import library

KEYS = [(seed, f"{kind}:{beat}:{state}") for seed in (1, 2) for kind in ("branch", "trust", "name") for beat in "abcdefgh" for state in ("x", "y", "z")]


@pytest.fixture(autouse=True)
def whole_again() -> Iterator[None]:
    yield
    use(Shard())


def test_every_run_has_exactly_one_owner_among_the_shards_and_each_shard_has_some():
    for count in (1, 2, 3, 4):
        shards = [Shard(i, count) for i in range(count)]
        assert all(sum(s.owns(*k) for s in shards) == 1 for k in KEYS)
        assert all(any(s.owns(*k) for k in KEYS) for s in shards)


def test_a_split_missing_a_shard_leaves_runs_unchecked():
    whole = [Shard(i, 4) for i in range(4)]
    assert not all(sum(s.owns(*k) for s in whole[:3]) == 1 for k in KEYS)
    assert all(sum(s.owns(*k) for s in whole) == 1 for k in KEYS)


def test_a_shard_is_read_as_i_of_n_counted_from_one_and_anything_else_is_refused():
    assert parse("1/2") == Shard(0, 2) and parse("2/2") == Shard(1, 2) and str(parse("2/3")) == "2/3"
    for bad in ("0/2", "3/2", "1", "a/b", ""):
        with pytest.raises(ValueError):
            parse(bad)


def _broken(monkeypatch: pytest.MonkeyPatch) -> None:
    real = preview_end_slot

    def wrong(state: State, world: World) -> EndSlotPreview:
        return replace(real(state, world), hours_unspent=99)

    monkeypatch.setattr("gotobeds_app.sim.step.preview_end_slot", wrong)


def test_a_planted_violation_goes_red_in_the_shard_that_owns_the_run_and_only_there(monkeypatch: pytest.MonkeyPatch):
    _broken(monkeypatch)
    seed, player = 4, "diligent"
    shards = [Shard(i, 2) for i in range(2)]
    owner = next(s for s in shards if s.owns(seed, player))
    other = next(s for s in shards if s is not owner)
    use(owner)
    owned = play(library(), seed, player, 8)
    use(other)
    skipped = play(library(), seed, player, 8)
    assert [f.violation.invariant for f in owned.failures] == ["end_slot_preview"]
    assert skipped.failures == () and skipped.log[:len(owned.log)] == owned.log and skipped.state.day >= 8
