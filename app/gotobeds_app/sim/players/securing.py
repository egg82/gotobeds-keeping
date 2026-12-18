"""Securing the path for every promise (#990, the careful policy): a policy with `secures` knows, for each promise owing a
remedy, how each input arrives (the shelf, what is coming, a cart lot, the herb bed), pays for that way before the due
day, and does not promise what no way reaches.

The promises are walked due soonest first (`claims`), each claiming what it will use from what the promises ahead left:
a unit of the remedy on the shelf or coming, else each input held or coming, else the earliest cart lot by its due day
that brings the input, with a price from the shelf for it. On that view:

- before a promise is made (a serve, pick or term), the run asks whether every promise still has a way, read by the
  engine's own `finish_refusal` on the state the promises ahead leave each one; when the new one leaves any without a
  way, it does not promise: it declines an offer, and lets an ordinary customer go, each for `Why.CAPACITY`
  (`declining.py`);
- in an afternoon, when a lot claimed has no price on the shelf, it first takes the sourcing that brings one (the herb
  bed's plants pay the cart), then, for the promise due soonest still lacking an input, the sourcing that brings the
  input when `Source` accepts it now;
- then it buys from the cart as the seeded players do (`stocking.py`'s stock-ahead buyer).

An owed setting aside comes before any buying, whose hours it would otherwise spend, and so does an owed make for a
promise due today; a make for a promise due later waits on the path step, whose lot a promise due sooner needs. It
reads only what the shop shows: the ledger, stock, what is coming, the cart's days and what `offers` lists."""

import functools
import random
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from gotobeds_app.engine import (
    Choose, Command, Make, Open, Refused, Serve, SetAside, Slot, Source, Sourcing, State, Terms, World,
    counter, is_offer, recipe_for,
)
from gotobeds_app.engine.state import replace
from gotobeds_app.engine.stock import take
from gotobeds_app.engine.supply.comes import comes_in, is_lot
from gotobeds_app.engine.supply.finish import finish_refusal

from .applied import applied
from .declining import Declined, PassedBy, Why, promised_kind
from .stocking import reachable, stock_ahead

PROMISING = (Serve, Choose, Terms)
"""The commands that can make a promise."""


@dataclass(frozen=True)
class Claim:
    entry: Open
    view: State
    """The state the promises ahead of it leave it: what they claimed taken off the shelf, out of what is coming, and their
    lots bought."""
    lacks: tuple[str, ...]
    """The inputs neither the shelf nor what is coming holds for it, each from a claimed lot or none."""
    unpaid: tuple[Sourcing, ...]
    """The lots it claimed that nothing left on the shelf pays for."""


def _arriving(state: State, world: World, item: str, by: int) -> int | None:
    """The index on `state.coming` of a unit of `item` arriving by day `by`, or None."""
    brings = {s.id: s.brings for s in world.content.sourcing}
    return next((i for i, c in enumerate(state.coming) if not c.arrived and c.day <= by
                 and any(x == item for x, _ in brings[c.sourcing])), None)


def _use(state: State, world: World, item: str, by: int) -> State | None:
    """`state` with a unit of `item` claimed from the shelf, else from what is coming by day `by`; None when neither has one."""
    if state.held(item) > 0:
        return take(state, ((item, 1),))
    i = _arriving(state, world, item, by)
    return None if i is None else replace(state, coming=state.coming[:i] + state.coming[i + 1:])


def _lot(state: State, world: World, item: str, by: int) -> tuple[Sourcing, int] | None:
    """The earliest cart lot not yet bought that brings `item` by day `by`, from today's afternoon on, with its day."""
    first = state.day if state.slot in (Slot.MORNING, Slot.AFTERNOON) else state.day + 1
    found = ((d, s) for d in range(first, by + 1) for s in world.content.sourcing
             if is_lot(world, s) and any(x == item for x, _ in s.brings) and d + s.arrives_in_days <= by
             and (s.id, d) not in state.bought and comes_in(world, s, d, Slot.AFTERNOON))
    day, lot = next(found, (0, None))
    return None if lot is None else (lot, day)


def claims(state: State, world: World) -> Iterator[Claim]:
    """Each promise owing a remedy with nothing set aside, due soonest first, with what the promises ahead leave it."""
    left = state
    for entry in sorted((o for o in state.ledger if o.owes is not None and not o.set_aside), key=lambda o: o.due):
        view, remedy = left, entry.owes or ""
        if (used := _use(left, world, remedy, entry.due)) is not None:
            left = used
            continue
        recipe = recipe_for(world, remedy)
        lacks: list[str] = []
        unpaid: list[Sourcing] = []
        for x, n in recipe.inputs if recipe is not None else ():
            for _ in range(n):
                if (used := _use(left, world, x, entry.due)) is not None:
                    left = used
                    continue
                lacks.append(x)
                found = _lot(left, world, x, entry.due)
                if found is None:
                    continue
                lot, day = found
                left = replace(left, bought=(*left.bought, (lot.id, day)))
                price = next((w for w in lot.wants if left.held(w) > 0), None)
                if price is None:
                    unpaid.append(lot)
                else:
                    left = take(left, ((price, 1),))
        yield Claim(entry, view, tuple(lacks), tuple(unpaid))


def wayless(state: State, world: World) -> frozenset[str]:
    """The promises the engine says can no longer be finished by their due day once the promises ahead have theirs."""
    return frozenset(c.entry.visit for c in claims(state, world)
                     if c.lacks and finish_refusal(c.view, world, c.entry.due, c.entry.owes or "") is not None)


def withheld(state: State, world: World, command: Command) -> Command | None:
    """In place of `command` when it would make a promise that leaves a promise without a way (`wayless`): a decline of
    the offer, or for an ordinary customer at the counter, letting them go; None to let `command` stand."""
    if not isinstance(command, PROMISING):
        return None
    try:
        after = applied(state, command, world)
    except Refused:
        return None
    made = {o.visit for o in after.ledger if o.owes is not None} - {o.visit for o in state.ledger if o.owes is not None}
    if not made or not wayless(after, world) - wayless(state, world):
        return None
    if is_offer(world, command.visit):
        return Declined(command.visit, Why.CAPACITY, promised_kind(state, after, command.visit))
    return PassedBy(command.visit, Why.CAPACITY, promised_kind(state, after, command.visit)) \
        if counter(state, world) == command.visit else None


def path_step(state: State, world: World) -> Source | None:
    """The afternoon's step on the promises' way (`claims`): the sourcing bringing the price of a lot claimed that
    nothing on the shelf pays, first, since the lots wait on it; else the sourcing bringing an input the promise due
    soonest lacks, if `Source` accepts it now."""
    if state.slot is not Slot.AFTERNOON:
        return None
    now, claimed = reachable(state, world), list(claims(state, world))
    pays = {w for claim in claimed for lot in claim.unpaid for w in lot.wants}
    found = next((s for s in now if any(x in pays for x, _ in s.brings)), None)
    found = found or next((s for c in claimed for s in now if any(x in c.lacks for x, _ in s.brings)), None)
    return None if found is None else Source(found.id)


def _due_today(state: State, world: World, command: Make) -> bool:
    makes = next((r.makes for r in world.content.recipes if r.id == command.recipe), None)
    return any(o.due <= state.day and o.owes == makes for o in state.ledger)


def securing[L](player: Callable[[State, L, World, random.Random], Command]) -> Callable[[State, L, World, random.Random], Command]:
    """`player`, except that it does not make a promise that leaves a promise without a way (`withheld`), and the
    promises' path step (`path_step`) and then the stock-ahead buyer have their turn before anything but a setting aside
    or a make for a promise due today; the path step comes before any other make. Asked once per state, as the run asks
    again for each retry: `player` is the steered player, whose answer for a state never changes."""
    last: list[tuple[State, Command]] = []

    def chosen(state: State, library: L, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        if isinstance(command, SetAside) or isinstance(command, Make) and _due_today(state, world, command):
            return command
        if isinstance(command, Make):
            return path_step(state, world) or command
        return withheld(state, world, command) or path_step(state, world) or stock_ahead(state, world) or command

    @functools.wraps(player)
    def secured(state: State, library: L, world: World, rng: random.Random) -> Command:
        if not last or last[0][0] is not state:
            last[:] = [(state, chosen(state, library, world, rng))]
        return last[0][1]
    return secured
