"""The cart readout: how many lots a run bought on the days the cart came, what paid each, and for each designed payment
squeeze whether it bound; a readout and never a gate (the gate on the cart is `missed_none_offered`, `guarantee/misses.py`).
A carter day is a cart afternoon the shop buys on (`players/stocking.py`, `cart_afternoon`) that the run reached.

A squeeze is a claim on something a lot's `wants` names (`players/paying.py`, `claims`): `owed:<remedy>` is the shop's last
unit of a remedy a commission is owed, `trade:<visit>` the unit a trade visit still wants. It is met on a carter afternoon the
shop holds the item and no more than the claims need. It `bound` when a lot was paid with the claimed item (a lot left unbought
is no payment, and not every policy buys on every cart day); it was paid `around` when it was met and no lot took the item; it
was `never` met when no carter afternoon found the shop so placed. Squeezes are read from the content, never named here."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Command, Source, State, World, lots_on
from gotobeds_app.engine.supply.source import price

from ..players.paying import contested, fodder
from ..players.stocking import cart_afternoon

BOUND, AROUND, NEVER = "bound", "around", "never"


def squeeze_keys(world: World) -> tuple[str, ...]:
    """Every designed squeeze: a remedy a lot takes in payment (`owed:`), and a trade visit that wants such an item (`trade:`)."""
    wants = {w for s in world.content.sourcing if s.supply.kind == "event" for w in s.wants} - fodder(world)
    owed = [f"owed:{r}" for r in sorted(wants)]
    return (*owed, *(f"trade:{v.id}" for v in world.content.visits if v.kind == "trade" and wants & set(v.wants)))


@dataclass
class Trades:
    carter_days: set[int] = field(default_factory=set[int])
    """The carter days reached."""
    traded_days: set[int] = field(default_factory=set[int])
    """Of those, the days a lot was bought."""
    bought: int = 0
    """Lots bought on carter days."""
    paid: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    """For each lot bought on a carter day, what paid it (`-` for nothing) and the lot."""
    met: dict[str, set[int]] = field(default_factory=dict[str, set[int]])
    """Per squeeze, the carter days some afternoon state met it."""
    took: dict[str, set[int]] = field(default_factory=dict[str, set[int]])
    """Per squeeze, the days a lot was paid with the item it claims."""

    def reach(self, state: State, world: World) -> None:
        if not (cart_afternoon(state, world) and lots_on(world, state.day)):
            return
        self.carter_days.add(state.day)
        for key, _ in contested(state, world):
            self.met.setdefault(key, set()).add(state.day)

    def record(self, before: State, command: Command, world: World) -> None:
        lots = {s.id: s for s in lots_on(world, before.day)}
        if isinstance(command, Source) and before.day in self.carter_days and command.sourcing in lots:
            self.bought += 1
            self.traded_days.add(before.day)
            paid = price(before, lots[command.sourcing], command.pays)
            self.paid.append(("-" if paid is None else paid, command.sourcing))
            for key, item in contested(before, world):
                if item == paid:
                    self.took.setdefault(key, set()).add(before.day)

    def squeezes(self, world: World) -> dict[str, str]:
        """Per designed squeeze, `bound`, `around` or `never` (see the module's account)."""
        return {key: BOUND if self.took.get(key)
                else AROUND if self.met.get(key) else NEVER for key in squeeze_keys(world)}

    def per_day(self) -> str | float:
        return "-" if not self.carter_days else round(self.bought / len(self.carter_days), 3)

    def share(self) -> str | float:
        return "-" if not self.carter_days else round(len(self.traded_days) / len(self.carter_days), 3)
