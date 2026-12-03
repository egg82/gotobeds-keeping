"""Where a run's estimated minutes go, by season and kind of command: a readout, never a failure.

Each command is priced by `readout.MINUTES` (an unpriced kind adds no minutes, and is listed) and lands in the season of the day it was given on, under its `beat_kind`;
a serve or a let-go at an ordinary customer's counter is `customer_<kind>`, so the customers' share is the sum of those."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

CUSTOMER = "customer_"


@dataclass
class Pacing:
    minutes: defaultdict[tuple[str, str], float] = field(default_factory=lambda: defaultdict(float))
    """Per (season, kind), the estimated minutes."""
    commands: Counter[tuple[str, str]] = field(default_factory=Counter[tuple[str, str]])
    """Per (season, kind), the commands applied, so a kind priced at nothing still shows."""

    unpriced: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])
    """The (season, kind) pairs whose kind has no price: their commands are counted, their time is in no minutes."""

    def record(self, season: str, kind: str, customer: bool, minutes: float | None) -> None:
        key = (season, f"{CUSTOMER}{kind}" if customer else kind)
        self.commands[key] += 1
        if minutes is None:
            self.unpriced.add(key)
        else:
            self.minutes[key] += minutes

    def total(self) -> float:
        return sum(self.minutes.values())

    def customer_total(self) -> float:
        return sum(m for (_, kind), m in self.minutes.items() if kind.startswith(CUSTOMER))
