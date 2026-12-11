"""The most played nights in a row reached with an empty ledger: a readout, never a failure. A lapsed stay holds no days
(docs/decisions/days.md, "Every played day is worth playing"), so a stay no longer adds to a run of such nights; the
ordinary skip bounds it."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Slot, State


@dataclass
class EmptyNights:
    most: int = 0
    """The longest run of consecutive nights reached, each with nothing on the ledger as it began."""
    run: int = 0
    seen: set[int] = field(default_factory=set[int])

    def reach(self, state: State) -> None:
        """Count the night of `state.day` once, as the run first stands in it."""
        if state.slot is not Slot.NIGHT or state.day in self.seen:
            return
        self.seen.add(state.day)
        self.run = 0 if state.ledger else self.run + 1
        self.most = max(self.most, self.run)
