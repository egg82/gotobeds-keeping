"""Readings of a state kept while it is asked about again: reading how far a way still reaches asks the same few states
(the one before a command and the one after) the same things many times over. Each is kept against the state's
identity and holds the state, so the id is never reused while kept; `State` is frozen, so a kept reading never goes
stale. Only the last few states are kept."""

from ..state import State

_SIZE = 8


class PerState[K, V]:
    """A dict of readings for each of the last few states (and world) asked about."""

    def __init__(self) -> None:
        self._kept: dict[int, tuple[State, object, dict[K, V]]] = {}

    def of(self, state: State, world: object = None) -> dict[K, V]:
        got = self._kept.get(id(state))
        if got is None or got[0] is not state or got[1] is not world:
            if len(self._kept) >= _SIZE:
                self._kept.clear()
            got = self._kept[id(state)] = (state, world, {})
        return got[2]
