"""Steered runs played across worker processes: each run is deterministic and independent of the others, so `jobs`
processes forked from this one play them and send the runs back in order, and the checks that read them are unchanged.
The pull request's `sim-sweep` job passes `--jobs` to fit its timeout; locally the default plays them in this process."""

import multiprocessing
from collections.abc import Callable
from typing import TypeVar

from gotobeds_app.content import Library

from ..run import Run, play
from .steer import Aim, steered

Steer = tuple[int, str, int, tuple[Aim, ...]]
"""One steered run: (seed, name, target day, aims), played with `walks=False`."""

T = TypeVar("T")
R = TypeVar("R")

_LIBRARY: list[Library] = []
_CHECKED: list[bool] = [True]
"""The library the forked workers inherit: set before the pool starts, so nothing but the steers is sent to them."""


def _play(steer: Steer) -> Run:
    seed, name, day, aims = steer
    return play(_LIBRARY[0], seed, name, day, using=steered(aims, walks=False), checked=_CHECKED[0])


def play_steered(library: Library, steers: list[Steer], jobs: int = 1, checked: bool = True) -> list[Run]:
    """Each steer's run, in order; across `jobs` forked processes when more than one. `checked` is `play`'s."""
    _LIBRARY[:] = [library]
    _CHECKED[:] = [checked]
    if jobs <= 1 or len(steers) < 2:
        return [_play(s) for s in steers]
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        return pool.map(_play, steers, chunksize=4)


def _call(job: tuple[Callable[[Library, T], R], T]) -> R:
    return job[0](_LIBRARY[0], job[1])


def map_forked(library: Library, fn: Callable[[Library, T], R], items: list[T], jobs: int = 1) -> list[R]:
    """`fn(library, item)` for each item, in order; across `jobs` forked processes when more than one. `fn` is a
    module-level function, so only its name and the item are sent to a worker."""
    _LIBRARY[:] = [library]
    if jobs <= 1 or len(items) < 2:
        return [fn(library, i) for i in items]
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        return pool.map(_call, [(fn, i) for i in items], chunksize=1)
