"""A season's turns at the counter (`counter/customers.py`): each villager comes once a round, in that round's shuffle."""

from collections.abc import Callable
from dataclasses import dataclass, field

from ...chance import block


@dataclass
class Round:
    """A season's turns: how many each villager has had, and so who is next."""
    seed: int
    season: str
    villagers: tuple[str, ...]
    turns: dict[str, int] = field(default_factory=dict[str, int])
    shuffles: dict[int, list[str]] = field(default_factory=dict[int, list[str]])

    def take(self, can: Callable[[str], bool]) -> str | None:
        """The villager who `can` come and has had the fewest turns, the earliest in that round's shuffle among them
        (round `k` is block `k` of the stream, `chance.py`, `nth`); None when no one can. A villager who could not come
        keeps their turns, so comes first once they can, and never holds the slot."""

        def key(v: str) -> tuple[int, int]:
            k = self.turns.get(v, 0)
            if k not in self.shuffles:
                self.shuffles[k] = block(self.seed, f"customers.{self.season}", k, self.villagers)
            return k, self.shuffles[k].index(v)

        who = min(filter(can, self.villagers), key=key, default=None)
        if who is not None:
            self.turns[who] = self.turns.get(who, 0) + 1
        return who
