"""A save's state: an immutable value, so a refused command cannot have changed anything."""

from dataclasses import dataclass

from .day import Slot


@dataclass(frozen=True)
class Open:
    """A commission on the ledger: diagnosis visit `visit`, servable until the end of day `due`. Once diagnosed with an
    outcome that hands over a counter remedy, it is owed: `owes` names that remedy and `outcome` the diagnosis's
    outcome id, both None until then."""
    visit: str
    due: int
    owes: str | None = None
    outcome: str | None = None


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

    beat: int = 0
    """How many of the current slot's beats are behind the player; the next is the one at the counter (`visits.py`)."""
    ledger: tuple["Open", ...] = ()
    """Open commissions, in the order they opened."""
    results: tuple[tuple[str, str], ...] = ()
    """(beat id, result) for every beat concluded, in order: a remedy's `outcome` id, `"traded"`, `"left"`, `"seen"`,
    or `"none"` for a commission whose deadline passed unserved."""
    stock: tuple[tuple[str, int], ...] = ()
    """What the shop holds, as (ingredient or counter remedy id, count) pairs sorted by id; an id held 0 times is
    absent (`stock.py`)."""

    def drawn(self, stream: str) -> int:
        return dict(self.draws).get(stream, 0)

    def held(self, item: str) -> int:
        return dict(self.stock).get(item, 0)
