"""The cart readout: how many lots a run bought on the days the cart came, a readout and never a gate (the gate on the
cart is `missed_none_offered`, `guarantee/misses.py`). A carter day is a cart afternoon the shop buys on
(`players/stocking.py`, `cart_afternoon`) that the run reached."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Command, Source, State, World, lots_on

from ..players.stocking import cart_afternoon


@dataclass
class Trades:
    carter_days: set[int] = field(default_factory=set[int])
    """The carter days reached."""
    traded_days: set[int] = field(default_factory=set[int])
    """Of those, the days a lot was bought."""
    bought: int = 0
    """Lots bought on carter days."""

    def reach(self, state: State, world: World) -> None:
        if cart_afternoon(state, world) and lots_on(world, state.day):
            self.carter_days.add(state.day)

    def record(self, before: State, command: Command, world: World) -> None:
        lots = {s.id for s in lots_on(world, before.day)}
        if isinstance(command, Source) and before.day in self.carter_days and command.sourcing in lots:
            self.bought += 1
            self.traded_days.add(before.day)

    def per_day(self) -> str | float:
        return "-" if not self.carter_days else round(self.bought / len(self.carter_days), 3)

    def share(self) -> str | float:
        return "-" if not self.carter_days else round(len(self.traded_days) / len(self.carter_days), 3)
