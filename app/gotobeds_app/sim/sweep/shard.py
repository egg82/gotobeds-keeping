"""Splitting the sweep's invariant checking across jobs: every run is played in every job, since the cross-run checks
(`branches/reached.py`) read them all, but a run's invariants and replay are checked only in the shard that owns its
(seed, player) name, so the shards' checked runs together are every run, once."""

import zlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Shard:
    """Shard `index` of `count`, `index` counted from 0."""
    index: int = 0
    count: int = 1

    def owns(self, seed: int, player: str) -> bool:
        return zlib.crc32(f"{seed}:{player}".encode()) % self.count == self.index

    def __str__(self) -> str:
        return f"{self.index + 1}/{self.count}"


def parse(text: str) -> Shard:
    """`"2/3"`: the second of three shards. Anything else is a `ValueError`."""
    first, _, of = text.partition("/")
    shard = Shard(int(first) - 1, int(of))
    if not 0 <= shard.index < shard.count:
        raise ValueError(f"shard {text!r}: want I/N with 1 <= I <= N")
    return shard


_ACTIVE: list[Shard] = [Shard()]


def use(shard: Shard) -> None:
    """Make `shard` the one every later `play` checks for; forked workers inherit it."""
    _ACTIVE[:] = [shard]


def owned(seed: int, player: str) -> bool:
    return _ACTIVE[0].owns(seed, player)
