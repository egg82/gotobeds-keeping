"""Chance, for flavour only: which villager comes in and what they say, never supply or outcomes (docs/decisions.md,
"The game is deterministic; chance decides flavour only"). One source per save, its seed, split into named streams
that never disturb each other.

Each stream is a shuffle bag: its draws, taken in consecutive blocks of `len(items)`, hold every item exactly once per
block, so nothing repeats before everything has come up. A draw is a pure function of the seed, the stream's name, how
many it has drawn before and `items`; its state is the count in `State.draws`, so replay reproduces it. The bag
property holds while a stream is always drawn with the same `items` in the same order."""

import random
from collections.abc import Sequence
from dataclasses import replace

from .state import State


def _order[T](seed: int, stream: str, block: int, items: Sequence[T]) -> list[T]:
    # Seeding Random with a str hashes it with SHA-512, so the order is the same in every process and Python run
    # (unlike hash(), which PYTHONHASHSEED salts).
    shuffled = list(items)
    random.Random(f"{seed}:{stream}:{block}").shuffle(shuffled)
    return shuffled


def draw[T](state: State, stream: str, items: Sequence[T]) -> tuple[T, State]:
    """The stream's next item, and the state with its count advanced. ValueError for empty `items`."""
    if not items:
        raise ValueError("draw from an empty bag")
    n = state.drawn(stream)
    item = _order(state.seed, stream, n // len(items), items)[n % len(items)]
    counts = dict(state.draws)
    counts[stream] = n + 1
    return item, replace(state, draws=tuple(sorted(counts.items())))
