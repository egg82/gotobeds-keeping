"""The cart readout: how many lots a run bought on the days the cart came, what paid each, and for each designed payment
squeeze whether it bound; a readout and never a gate (the gate on the cart is `missed_none_offered`, `guarantee/misses.py`).
A carter day is a cart afternoon the shop buys on (`players/stocking.py`, `cart_afternoon`) that the run reached.

A squeeze is a claim on something a lot's `wants` names. `owed:<remedy>` and `held:<plant>` are an item held for an open
promise (`engine/supply/needs.py`, `held_for`, the one reading the engine's refusal and the pay label share): a remedy a
commission is owed, a plant a forgetting's bundle binds. `trade:<visit>` is the unit a trade visit still wants (`players/paying.py`,
`claims`), which no promise holds. It is met on a carter afternoon the shop holds the item held for a promise, or holds no more
of a trade's item than it needs. It `bound` when the choice was put: a lot on offer that the engine refuses `held_for_promise`
and no route goes around (`around.py`: a bed herb, other stock, another lot or a remake in time that keeps every promise
whatever the player then did; a player that reads the label lets the lot go, and the squeeze still bound). It was paid `around`
when it was met and the choice was not put; it was `never` met when no carter afternoon found the shop so placed. Whether a bound squeeze was then paid with the item or the lot let go is
its own count (`paid`, `let_go`). Squeezes are read from the content, never named here."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Command, Source, State, World, lots_on, placed_day
from gotobeds_app.engine.supply.source import offers, price

from gotobeds_app.engine.supply.needs import held_for

from ..players.paying import contested, fodder
from ..players.stocking import cart_afternoon
from .around import goes_around

BOUND, AROUND, NEVER = "bound", "around", "never"
PAID, LET_GO = "paid", "let_go"


def squeeze_keys(world: World) -> tuple[str, ...]:
    """Every designed squeeze: a remedy a lot takes in payment that a reply can owe (`owed:`), a plant it takes that a forgetting
    binds (`held:`), and a trade visit that wants such a remedy, placed on a day after a cart has come (`trade:`); one settled
    before any cart is never met."""
    content = world.content
    lots = {w for s in content.sourcing if s.supply.kind == "event" for w in s.wants}
    wants = lots - fodder(world)
    owable = {r.hands_over for v in content.visits for r in v.on_outcome.values() if r.hands_over is not None}
    bound = {x for f in world.forgettings.values() for x in f.binds} & lots
    first_cart = next((d for d in range(1, (max((p.day for p in content.days.played), default=0)) + 1) if lots_on(world, d)), None)
    owed = [f"owed:{r}" for r in sorted(wants & owable)]
    return (*owed, *(f"held:{x}" for x in sorted(bound - owable)), *(f"trade:{v.id}" for v in content.visits if v.kind == "trade" and wants & set(v.wants)
                     and first_cart is not None and (placed_day(content, v.id) or 0) > first_cart))


def held_key(world: World, item: str) -> str:
    """The squeeze an item held for a promise belongs to: `owed:` for a remedy a reply can owe, else `held:`."""
    owable = {r.hands_over for v in world.content.visits for r in v.on_outcome.values() if r.hands_over is not None}
    return f"owed:{item}" if item in owable else f"held:{item}"


def trade_claims(state: State, world: World) -> tuple[tuple[str, str], ...]:
    return tuple((key, item) for key, item in contested(state, world) if key.startswith("trade:"))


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
    presented: dict[str, set[int]] = field(default_factory=dict[str, set[int]])
    """Per squeeze, the carter days a lot was refused `held_for_promise` with the item among its held wants and no way around."""
    took: dict[str, set[int]] = field(default_factory=dict[str, set[int]])
    """Per squeeze, the days a lot was paid with the item it claims."""

    def reach(self, state: State, world: World) -> None:
        if not (cart_afternoon(state, world) and lots_on(world, state.day)):
            return
        self.carter_days.add(state.day)
        wants = {w for o in offers(state, world) if o.sourcing.supply.kind == "event" for w in o.sourcing.wants}
        for item in wants:
            if state.held(item) > 0 and held_for(state, world, item):
                self.met.setdefault(held_key(world, item), set()).add(state.day)
        for key, _ in trade_claims(state, world):
            self.met.setdefault(key, set()).add(state.day)
        for o in offers(state, world):
            if o.refused == "held_for_promise" and not goes_around(state, world, o.sourcing.id):
                for item in o.sourcing.wants:
                    if state.held(item) > 0:
                        self.presented.setdefault(held_key(world, item), set()).add(state.day)

    def record(self, before: State, command: Command, world: World) -> None:
        lots = {s.id: s for s in lots_on(world, before.day)}
        if isinstance(command, Source) and before.day in self.carter_days and command.sourcing in lots:
            self.bought += 1
            self.traded_days.add(before.day)
            paid = price(before, world, lots[command.sourcing], command.pays)
            self.paid.append(("-" if paid is None else paid, command.sourcing))
            if paid is not None and held_for(before, world, paid):
                self.took.setdefault(held_key(world, paid), set()).add(before.day)
            for key, item in trade_claims(before, world):
                if item == paid:
                    self.took.setdefault(key, set()).add(before.day)

    def squeezes(self, world: World) -> dict[str, str]:
        """Per designed squeeze, `bound`, `around` or `never` (see the module's account)."""
        return {key: BOUND if self.presented.get(key)
                else AROUND if self.met.get(key) else NEVER for key in squeeze_keys(world)}

    def settled(self, world: World) -> dict[str, str]:
        """Per bound squeeze, `paid` when a lot was paid with the claimed item and `let_go` when the choice was put and none was."""
        return {key: PAID if self.took.get(key) else LET_GO for key, o in self.squeezes(world).items() if o == BOUND}

    def per_day(self) -> str | float:
        return "-" if not self.carter_days else round(self.bought / len(self.carter_days), 3)

    def share(self) -> str | float:
        return "-" if not self.carter_days else round(len(self.traded_days) / len(self.carter_days), 3)
