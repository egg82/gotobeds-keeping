"""Readings kept while they are asked again: how far a way still reaches asks the same few states (the one before a
command and the one after) the same things many times over, and every reader asks the content for the same indexes.

A reading is kept against its owner (a `State`, the `Content`, or one field of a `State` when the reading reads nothing
else) and the world it was read in, by identity, for the last few owners asked about. Each entry holds its owner, so the owner's id is never reused while the entry is kept, and an
owner is frozen, so a kept reading never goes stale.

The api reads several saves at once, one per thread of its handler pool, so these hold under threads: `of` reads the
entry once and checks it is the caller's own owner and world before handing back its dict, so no thread is ever handed
another's; another thread clearing the entries only drops them, and a thread keeps the dict it was handed. A reader
puts each reading into that dict whole, in one assignment (never filled in place), so a thread reading the same owner
sees a reading whole or not at all. Two threads may each work a reading out; it is the same reading either way."""

from typing import Any

_SIZE = 8
_NOBODY = object()


class Kept[K, V]:
    """A dict of readings for each of the last few owners (and worlds) asked about."""

    def __init__(self) -> None:
        self._kept: dict[int, tuple[Any, Any, dict[K, V]]] = {}
        self._last: tuple[Any, Any, dict[K, V]] = (_NOBODY, _NOBODY, {})
        """The entry asked for last, checked first: a reader asks the same owner many times in a row."""

    def of(self, owner: object, world: object = None) -> dict[K, V]:
        got = self._last
        if got[0] is owner and got[1] is world:
            return got[2]
        got = self._kept.get(id(owner))
        if got is None or got[0] is not owner or got[1] is not world:
            if len(self._kept) >= _SIZE:
                self._kept.clear()
            fresh: dict[K, V] = {}
            got = (owner, world, fresh)
            self._kept[id(owner)] = got
        self._last = got
        return got[2]
