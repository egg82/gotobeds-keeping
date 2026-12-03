"""Where a run's estimated minutes go, by season and kind of command: a readout, never a failure.

Each command is priced by `readout.MINUTES` and lands in the season of the day it was given on, under its `beat_kind`;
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

    def record(self, season: str, kind: str, customer: bool, minutes: float) -> None:
        key = (season, f"{CUSTOMER}{kind}" if customer else kind)
        self.minutes[key] += minutes
        self.commands[key] += 1

    def total(self) -> float:
        return sum(self.minutes.values())

    def customer_total(self) -> float:
        return sum(m for (_, kind), m in self.minutes.items() if kind.startswith(CUSTOMER))
