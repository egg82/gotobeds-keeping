"""Commissions settled with nothing, split by whose doing (#1004): let go by the run's own choice, a `LetItGo` it issued
(`players/letting_go.py`), or lapsed. Per season, with the first day the run let one go: a readout, never a failure."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import Command, LetItGo, State, World

NOTHING = ("none", "let_go")
"""The results of a commission settled with nothing: lapsed, or an ordinary customer's promise let go (docs/decisions/counter.md,
"An ordinary customer let down is echoed"); a patron's let go records `"none"`."""


@dataclass
class Lapses:
    let_go: Counter[str] = field(default_factory=Counter[str])
    """Per season, commissions the run let go."""
    lapsed: Counter[str] = field(default_factory=Counter[str])
    """Per season, commissions that ran out unserved without the run letting them go."""
    first_let_go: int | None = None
    """The first day the run let one go; None when it never did."""

    def record(self, before: State, after: State, world: World, command: Command) -> None:
        chosen = command.visit if isinstance(command, LetItGo) else None
        season = world.calendar.facts(before.day).season or "-"
        for beat, result in after.results[len(before.results):]:
            if result not in NOTHING:
                continue
            if beat == chosen:
                self.let_go[season] += 1
                self.first_let_go = before.day if self.first_let_go is None else self.first_let_go
            else:
                self.lapsed[season] += 1
