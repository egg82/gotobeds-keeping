"""A commission lapsed owing a remedy is a miss, and the readout says whose it was (docs/decisions/trade.md, "The cart's
lots turn in a fixed order"): the player's, when every input of the remedy could be sourced one sourcing a day in the window
from when it was owed to its due day, or the shop's, when none was offered, which is a failure. A commission the run let go
itself (a `LetItGo` it issued, `players/letting_go.py`) is its choice and no miss, though one let go with no source offered
is still the shop's failure."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Command, LetItGo, State, World, short_between, unsourced_between

from ..violation import NONE_OFFERED, Violation
from .lapses import NOTHING


@dataclass
class Misses:
    windows: dict[str, tuple[int, int, str]] = field(default_factory=dict[str, tuple[int, int, str]])
    """Per commission owing a remedy, the day it was first seen owed, its due day and the remedy."""
    offered: int = 0
    """Misses where a source of every input was offered in the window: the player's choice."""
    none_offered: int = 0
    """Misses where no source was offered for some input, or the inputs could not be sourced a day at a time."""
    let_go: int = 0
    """Commissions owing a remedy the run let go itself, with a source of every input offered: no miss."""

    def record(self, before: State, after: State, world: World, command: Command) -> list[Violation]:
        for o in after.ledger:
            if o.owes is not None and not o.set_aside:
                self.windows.setdefault(o.visit, (after.day, o.due, o.owes))
        found: list[Violation] = []
        for beat, result in after.results[len(before.results):]:
            window = self.windows.pop(beat, None)
            if result not in NOTHING or window is None:
                continue
            first, due, remedy = window
            if short_between(world, remedy, first, due) or unsourced_between(world, remedy, first, due):
                self.none_offered += 1
                found.append(Violation(NONE_OFFERED, f"{beat} lapsed owing {remedy} with no source offered from day {first} to day {due}"))
            elif isinstance(command, LetItGo) and command.visit == beat:
                self.let_go += 1
            else:
                self.offered += 1
        return found
