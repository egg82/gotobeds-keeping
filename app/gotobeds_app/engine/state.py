"""A save's state: an immutable value, so a refused command cannot have changed anything."""

from dataclasses import dataclass

from .day import Slot


@dataclass(frozen=True)
class State:
    seed: int
    day: int
    """1 on the first day; grows by one each time the night ends."""
    slot: Slot
    hours_left: int
    """Hours still to spend in this slot: never below 0."""
    turn: int
    """Commands applied so far: a save's log length."""
    draws: tuple[tuple[str, int], ...] = ()
    """How many items each chance stream has drawn, as (stream, count) pairs sorted by stream; a stream never drawn
    is absent."""

    def drawn(self, stream: str) -> int:
        return dict(self.draws).get(stream, 0)
