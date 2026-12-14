"""The stock-ahead buyer every seeded player asks first on a cart afternoon (not the one a day's `event_hold: false` gives
the cart as shipped): the player keeps each good a lot brings at a target, what open promises lack plus what the next seven
days' customers are expected to need, buys the offered lot furthest below its target first, and tends the herb bed first
when a lot wanted has nothing to pay it with. It reads only what the shop shows (the ledger, stock, the days on the strip,
the pool): never who is drawn or what is wrong with them. Deterministic."""

import functools
import math
import random
from collections import Counter
from collections.abc import Callable

from gotobeds_app.engine import Command, Slot, Source, Sourcing, State, World, offers, recipe_for, sourceable, wanted
from gotobeds_app.engine.passing.kept import Kept

AHEAD_DAYS = 7
"""The days after today whose customers the target counts."""

_shares = Kept[str | None, dict[str, float]]()


def cart_goods(world: World) -> frozenset[str]:
    """Every good a lot on the cart brings."""
    return frozenset(x for s in world.content.sourcing if s.supply.kind == "event" for x, _ in s.brings)


def _needs(world: World, remedy: str | None) -> list[str]:
    recipe = None if remedy is None else recipe_for(world, remedy)
    return [] if recipe is None else [x for x, _ in recipe.inputs if x in cart_goods(world)]


def lacking(state: State, world: World, only: frozenset[tuple[str, str]] | None = None) -> Counter[str]:
    """Per good, the open promises owing a remedy it makes that the shop holds none of and has not set aside; with `only`,
    just those whose (visit, outcome) it names."""
    out: Counter[str] = Counter()
    for o in state.ledger:
        if o.owes is not None and not o.set_aside and state.held(o.owes) == 0 and (only is None or (o.visit, o.outcome or "") in only):
            out.update(_needs(world, o.owes))
    return out


def share(world: World, season: str | None) -> dict[str, float]:
    """Per good, the share of `season`'s pool whose visit hands over a remedy made from it."""
    kept = _shares.of(world.content, world)
    if season not in kept:
        pool = world.content.customers.of(season) if world.content.customers is not None else ()
        found: Counter[str] = Counter()
        for c in pool:
            visit = world.content.visit_by_id[c.visit]
            found.update({x for r in visit.on_outcome.values() if r.meets == "real_problem" and r.hands_over is not None
                          for x in _needs(world, r.hands_over)})
        kept[season] = {x: n / len(pool) for x, n in found.items()}
    return kept[season]


def coming(state: State, world: World) -> int:
    """The ordinary customers the next `AHEAD_DAYS` played days write down."""
    days = (world.content.played_by_day.get(d) for d in range(state.day + 1, state.day + 1 + AHEAD_DAYS))
    return sum(wanted(world.content, p, s) for p in days if p is not None for s in (Slot.MORNING, Slot.AFTERNOON))


def goal(state: State, world: World) -> Counter[str]:
    """Per good, what the shop should hold: what open promises lack, and the next days' customers' expected share of it."""
    out = lacking(state, world)
    ahead = coming(state, world)
    for x, s in share(world, world.calendar.facts(state.day).season).items():
        out[x] += math.ceil(ahead * s)
    return out


def reachable(state: State, world: World) -> tuple[Sourcing, ...]:
    """The sourcings `Source` would accept now, then those it refuses only as `held_for_promise`: a player naming a
    payment (`paying.py`) can still take those."""
    held = tuple(o.sourcing for o in offers(state, world) if o.refused == "held_for_promise")
    return (*sourceable(state, world), *held)


def buy(state: State, world: World, target: Counter[str]) -> Source | None:
    """The offered lot whose good is furthest below `target` (ties by id); the herb bed first when that lot has nothing to pay it."""
    short = sorted(((target[x] - state.held(x), o) for o in offers(state, world) if o.sourcing.supply.kind == "event"
                    for x, _ in o.sourcing.brings[:1] if target[x] - state.held(x) > 0),
                   key=lambda s: (-s[0], s[1].sourcing.id))
    for _, o in short:
        if o.refused is None:
            return Source(o.sourcing.id)
    if any(o.refused == "not_in_stock" for _, o in short):
        bed = next((s for s in sourceable(state, world) if s.supply.kind == "herb_bed"), None)
        return None if bed is None else Source(bed.id)
    return None


def cart_afternoon(state: State, world: World) -> bool:
    """A cart afternoon the shop buys on: not the day the content marks `event_hold: false`."""
    played = world.content.played_by_day.get(state.day)
    return state.slot is Slot.AFTERNOON and (played is None or played.event_hold)


_ahead_of: list[tuple[State, World, Source | None]] = []


def stock_ahead(state: State, world: World) -> Source | None:
    """The lot bought ahead, kept for the state asked about last: a step asks the same state once per retry."""
    if not _ahead_of or _ahead_of[0][0] is not state or _ahead_of[0][1] is not world:
        _ahead_of[:] = [(state, world, buy(state, world, goal(state, world)) if cart_afternoon(state, world) else None)]
    return _ahead_of[0][2]


def asking_first[L](player: Callable[[State, L, World, random.Random], Command]) -> Callable[[State, L, World, random.Random], Command]:
    """`player`, after the stock-ahead buyer has had its turn."""
    @functools.wraps(player)
    def asked(state: State, library: L, world: World, rng: random.Random) -> Command:
        return stock_ahead(state, world) or player(state, library, world, rng)
    return asked
