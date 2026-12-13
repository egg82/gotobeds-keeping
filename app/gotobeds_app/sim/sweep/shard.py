"""Splitting the sweep across jobs: the steered runs (the branch, term-band and name runs) are each played in the one shard
that owns their (seed, name), so the shards' runs together are every run, once, and a run's invariants and replay are
checked where it is played. The checks across runs (`branches/reached.py`) that ask whether anything reached something
read the shard's own runs only, so a shard writes what its runs did not reach (`summary.py`) and
`tools/check_sweep_summaries.py` fails what no shard reached."""

import zlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")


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


def active() -> Shard:
    return _ACTIVE[0]


def owned(seed: int, player: str) -> bool:
    return _ACTIVE[0].owns(seed, player)


_ALL: list[str] = []
_OWNED: list[str] = []
_SLICED: list[Callable[[Sequence[str]], list[int]]] = []


def sliced(keep: Callable[[Sequence[str]], list[int]] | None) -> None:
    """Play only the runs `keep` picks from each call's names (`slice.py`'s `Slice.keep`), or every run with None."""
    _SLICED[:] = [] if keep is None else [keep]


def mine(steers: Sequence[tuple[int, str]]) -> list[int]:
    """The positions in `steers`, each a run's (seed, name), of those this shard plays (of the slice's, with one in use);
    every name in play is recorded for the summary, so the shards' lists can be checked to hold every run once."""
    names = [f"{seed}:{name}" for seed, name in steers]
    chosen = _SLICED[0]([name for _, name in steers]) if _SLICED else range(len(steers))
    keep = [i for i in chosen if owned(*steers[i])]
    _ALL.extend(names[i] for i in chosen)
    _OWNED.extend(names[i] for i in keep)
    return keep


def pick(items: Sequence[T], keep: list[int]) -> list[T]:
    return [items[i] for i in keep]


_GROUPS: dict[str, list[str]] = {}
_MISSED: dict[str, str] = {}


def grouped(group: str, units: Sequence[str]) -> None:
    """`group` is one run played in parts, each `units` name a part, that came if any part did; a shard records every group
    it meets, and the parts it played that did not come through `missed`."""
    _GROUPS[group] = list(units)


def missed(unit: str, detail: str) -> None:
    _MISSED[unit] = detail


def parts() -> tuple[dict[str, list[str]], dict[str, str]]:
    """Each group's parts this process met, and the parts it played that did not come, each with what it said."""
    return dict(_GROUPS), dict(_MISSED)


def recorded() -> tuple[list[str], list[str]]:
    """Every steered run's name this process met, and those it played."""
    return sorted(_ALL), sorted(_OWNED)


def fresh() -> None:
    """Forget every run, group and miss recorded, as a new process would have none."""
    for record in (_ALL, _OWNED, _GROUPS, _MISSED):
        record.clear()
