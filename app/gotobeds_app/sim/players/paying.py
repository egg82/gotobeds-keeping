"""What a stocking player pays a cart lot with. `Source.pays` names which of a lot's `wants` goes, and left unnamed the engine
takes the first the shop holds; a policy that names a strategy (`Policy.pays`) has every lot it buys carry the pick:

- `fodder_first`: a herb-bed plant, else a remedy;
- `remedy_first`: a remedy, keeping the herbs, else a plant;
- `protects_owed`: a remedy nobody is owed first, then a plant; when only an owed remedy would pay, it tends the herb bed
  first, if it can, and pays with the plant.

A unit is owed when open commissions owing the remedy, not yet set aside, are as many as the shop holds, or a trade visit
the run has not settled wants it. The designed squeezes are those claims on the lots' own `wants` (`guarantee/trades.py`)."""

import functools
import random
from collections.abc import Callable
from collections import Counter

from gotobeds_app.engine import Command, Source, State, World, Sourcing, sourceable
from gotobeds_app.engine.supply.needs import held_for

STRATEGIES = ("fodder_first", "remedy_first", "protects_owed")


def fodder(world: World) -> frozenset[str]:
    """The plants the herb bed brings: what a lot's `wants` pays in as fodder rather than a remedy."""
    return frozenset(x for s in world.content.sourcing if s.supply.kind == "herb_bed" for x, _ in s.brings)


def claims(state: State, world: World) -> tuple[tuple[str, str, int], ...]:
    """(squeeze, item, units) for each claim on a held item: `owed:<remedy>` for the open commissions owing it that have
    none set aside, `trade:<visit>` for a trade visit not yet settled that wants it."""
    owed = Counter(o.owes for o in state.ledger if o.owes is not None and not o.set_aside)
    settled = {beat for beat, _ in state.results}
    trades = tuple((f"trade:{v.id}", w, 1) for v in world.content.visits if v.kind == "trade" and v.id not in settled for w in v.wants)
    return (*((f"owed:{r}", r, n) for r, n in sorted(owed.items())), *trades)


def contested(state: State, world: World) -> tuple[tuple[str, str], ...]:
    """(squeeze, item) for each item the shop holds no more of than its claims need."""
    return tuple((key, item) for key, item, units in claims(state, world) if 0 < state.held(item) <= units)


def pays_with(state: State, world: World, sourcing: Sourcing, strategy: str) -> str | None:
    """What `strategy` pays `sourcing` with from `state`: a player who reads the pay label never names a want held for an
open promise (`held_for`), so None when the shop holds none of its `wants` but those, and the lot goes."""
    held = [w for w in sourcing.wants if state.held(w) > 0 and not held_for(state, world, w)]
    herbs = [w for w in held if w in fodder(world)]
    remedies = [w for w in held if w not in herbs]
    spoken = {item for _, item in contested(state, world)}
    free = [r for r in remedies if r not in spoken]
    order = {"fodder_first": herbs + remedies, "remedy_first": remedies + herbs, "protects_owed": free + herbs + remedies}[strategy]
    return order[0] if order else None


def paying[L](player: Callable[[State, L, World, random.Random], Command], strategy: str) -> Callable[[State, L, World, random.Random], Command]:
    """`player`, except that a `Source` it issues for a sourcing that wants something names what `strategy` pays with."""
    @functools.wraps(player)
    def paid(state: State, library: L, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        if not isinstance(command, Source) or command.pays is not None:
            return command
        sourcing = next((s for s in world.content.sourcing if s.id == command.sourcing), None)
        if sourcing is None or not sourcing.wants:
            return command
        pays = pays_with(state, world, sourcing, strategy)
        bed = next((x for x in sourceable(state, world) if x.supply.kind == "herb_bed"), None)
        if strategy == "protects_owed" and bed is not None and pays in {item for _, item in contested(state, world)}:
            return Source(bed.id)
        return Source(command.sourcing, pays)
    return paid
