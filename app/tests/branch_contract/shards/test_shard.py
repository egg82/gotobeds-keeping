"""The sweep's shards (`sim/sweep/shard.py`): each steered run is played, and so checked, in exactly one shard, the shards' runs
together are the unsharded runs, and a shard goes red on a violation in a run it owns and plays none it does not."""
from collections.abc import Iterator
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import EndSlotPreview, State, World, preview_end_slot
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches import check_branches, gated
from gotobeds_app.sim.branches.steer import steered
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


BEATS = frozenset(b for b, _, _ in list(gated(library().world()))[:6])


def _played(count: int) -> list[list[str]]:
    """The steered runs each shard of `count` plays of the first beats, by name."""
    out: list[list[str]] = []
    for i in range(count):
        use(Shard(i, count))
        out.append(sorted(b.run.player for b in check_branches(library(), only=BEATS)))
    return out


def test_the_shards_steered_runs_together_are_the_unsharded_runs_once_each(monkeypatch: pytest.MonkeyPatch):
    def stood(lib: Library, seed: int, name: str, day: int, **_: object) -> Run:
        return play(lib, seed, name, 1, using=steered((), walks=False), checked=False)  # the names are judged, not the play

    monkeypatch.setattr("gotobeds_app.sim.branches.pool.play", stood)
    use(Shard())
    whole = sorted(b.run.player for b in check_branches(library(), only=BEATS))
    assert len(whole) >= 5
    for count in (2,):
        legs = _played(count)
        assert all(legs) and sorted(n for leg in legs for n in leg) == whole


def test_a_planted_violation_in_a_steered_run_goes_red_in_that_runs_shard_only(monkeypatch: pytest.MonkeyPatch):
    _broken(monkeypatch)
    use(Shard())
    red = sorted(b.run.player for b in check_branches(library(), only=BEATS) if b.failures)
    assert len(red) >= 5
    for i in range(3):
        use(Shard(i, 3))
        shard = check_branches(library(), only=BEATS)
        assert [b.run.player for b in shard if b.failures] == [b.run.player for b in shard]
        assert sorted(b.run.player for b in shard if b.failures) == sorted(n for n in red if Shard(i, 3).owns(1, n))
