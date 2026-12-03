"""Where a run's estimated minutes go, by season and kind of command: a readout, never a failure.

Each command lands in the season of the day it was given on, under its `beat_kind`; a serve or a let-go at an ordinary
customer's counter is `customer_<kind>`, so the customers' share is the sum of those. Two prices are kept apart, never
blended: the model's (`readout.MINUTES`, every kind) and real play's (`measured.MEASURED`, only the kinds it covers)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .measured import Measured

CUSTOMER = "customer_"


@dataclass
class Pacing:
    model: defaultdict[tuple[str, str], float] = field(default_factory=lambda: defaultdict(float))
    """Per (season, kind), the minutes at the model's prices."""
    measured: defaultdict[tuple[str, str], float] = field(default_factory=lambda: defaultdict(float))
    """Per (season, kind) real play measured, the minutes at its medians; a kind it has not measured has no entry."""
    commands: Counter[tuple[str, str]] = field(default_factory=Counter[tuple[str, str]])
    """Per (season, kind), the commands applied."""

    def record(self, season: str, kind: str, customer: bool, model: float, real: Measured | None) -> None:
        key = (season, f"{CUSTOMER}{kind}" if customer else kind)
        self.commands[key] += 1
        self.model[key] += model
        if real is not None:
            self.measured[key] += real.median

    def total(self) -> float:
        return sum(self.model.values())

    def measured_total(self) -> float:
        return sum(self.measured.values())

    def customer_total(self) -> float:
        return sum(m for (_, kind), m in self.model.items() if kind.startswith(CUSTOMER))
