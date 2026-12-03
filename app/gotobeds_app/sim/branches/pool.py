"""Steered runs played across worker processes: each run is deterministic and independent of the others, so `jobs`
processes forked from this one play them and send the runs back in order, and the checks that read them are unchanged.
A check that reads one run alone (a branch's judge) is made in the worker that played it.
The pull request's `sim-sweep` job passes `--jobs` to fit its timeout; locally the default plays them in this process."""

import multiprocessing
from collections.abc import Callable, Iterator
from multiprocessing.pool import Pool
from typing import TypeVar, cast

from gotobeds_app.content import Library

from ..run import Run, play
from .steer import Aim, steered

Steer = tuple[int, str, int, tuple[Aim, ...]]
"""One steered run: (seed, name, target day, aims), played with `walks=False`."""

T = TypeVar("T")
R = TypeVar("R")
J = TypeVar("J")

_LIBRARY: list[Library] = []
_CHECKED: list[bool] = [True]
"""The library the forked workers inherit: set before the pool starts, so nothing but the steers is sent to them."""


def _play(steer: Steer) -> Run:
    seed, name, day, aims = steer
    return play(_LIBRARY[0], seed, name, day, using=steered(aims, walks=False), checked=_CHECKED[0])


_JUDGED: list[tuple[Steer, Callable[[Run], object]]] = []
"""Each steer with its judge, inherited by the forked workers like the library: only an index is sent to them."""


def _judged(i: int) -> object:
    steer, judge = _JUDGED[i]
    return judge(_play(steer))


def play_judged(library: Library, steers: list[Steer], judges: list[Callable[[Run], J]], jobs: int = 1,
                checked: bool = True) -> list[J]:
    """Each steer's run judged by its judge, in order; across `jobs` forked processes when more than one, each run
    judged where it was played. `checked` is `play`'s."""
    _LIBRARY[:] = [library]
    _CHECKED[:] = [checked]
    _JUDGED[:] = list(zip(steers, judges, strict=True))
    if jobs <= 1 or len(steers) < 2:
        return [judge(_play(s)) for s, judge in zip(steers, judges)]
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        return cast(list[J], pool.map(_judged, range(len(steers)), chunksize=4))


def _itself(run: Run) -> Run:
    return run


def play_steered(library: Library, steers: list[Steer], jobs: int = 1, checked: bool = True) -> list[Run]:
    """Each steer's run, in order; across `jobs` forked processes when more than one. `checked` is `play`'s."""
    return play_judged(library, steers, [_itself] * len(steers), jobs, checked)


def _call(job: tuple[Callable[[Library, T], R], T]) -> R:
    return job[0](_LIBRARY[0], job[1])


class Forked:
    """`library` and, when `jobs` is more than one, `jobs` processes forked with it on the first map that needs them,
    kept for every map until the block ends: a search that plays its runs in rounds forks once."""

    def __init__(self, library: Library, jobs: int = 1) -> None:
        self.library, self.jobs = library, jobs
        self._pool: Pool | None = None

    def __enter__(self) -> "Forked":
        _LIBRARY[:] = [self.library]
        return self

    def __exit__(self, *_: object) -> None:
        if self._pool is not None:
            self._pool.terminate()

    def map(self, fn: Callable[[Library, T], R], items: list[T]) -> list[R]:
        """`fn(library, item)` for each item, in order. `fn` is a module-level function, so only its name and the item
        are sent to a worker."""
        return list(self.each(fn, items))

    def each(self, fn: Callable[[Library, T], R], items: list[T]) -> Iterator[R]:
        """`map`'s answers one at a time, in order, each as soon as it and those before it are done: a caller printing
        each holds none it has printed. Read it inside the block."""
        if self.jobs <= 1 or len(items) < 2:
            return (fn(self.library, i) for i in items)
        if self._pool is None:
            self._pool = multiprocessing.get_context("fork").Pool(self.jobs)
        return self._pool.imap(_call, [(fn, i) for i in items], chunksize=1)


def map_forked(library: Library, fn: Callable[[Library, T], R], items: list[T], jobs: int = 1) -> list[R]:
    """`fn(library, item)` for each item, in order; across `jobs` forked processes when more than one."""
    with Forked(library, jobs) as pool:
        return pool.map(fn, items)
