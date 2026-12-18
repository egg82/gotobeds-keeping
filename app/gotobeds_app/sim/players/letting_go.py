"""When a squeeze forces it, letting a pool promise go (#1004's sim side): a policy with `lets_go` issues `LetItGo` on an
ordinary customer's promise it can no longer finish by its due day, and the let-go is its choice, never a miss
(`guarantee/misses.py`). Patrons are never let go by this rule.

The question is asked only where it can be true: a promise owing a remedy, nothing set aside, that the shelf and what is
coming by its due day leave no unit for once the promises ahead of it have theirs (the squeeze: ahead means made first for
an obliging player, due sooner otherwise, as `for_whom` settles a scarce remedy). It is answered by the engine's own
reading of whether the remedy can still be finished by that day (`supply/finish.py`, `finish_refusal`: each missing input
sourced where the engine lets it, then the make), the one the ledger shows the player, read with the held units the
promises ahead claim taken off the shelf."""

import functools
import random
from collections.abc import Callable

from gotobeds_app.engine import Command, LetItGo, Open, Refused, State, World, is_customer
from gotobeds_app.engine.stock import take
from gotobeds_app.engine.supply.finish import finish_refusal

from .applied import applied


def _coming(state: State, world: World, item: str, due: int) -> int:
    """Units of `item` on their way that arrive by `due`."""
    brings = {s.id: s.brings for s in world.content.sourcing}
    return sum(n for c in state.coming if not c.arrived and c.day <= due for x, n in brings[c.sourcing] if x == item)


def squeezed(state: State, world: World, obliging: bool) -> list[Open]:
    """The pool promises owing a remedy that the shelf and what is coming by their due day leave no unit for, once the
    promises ahead of them (all owing it, patrons included) have theirs."""
    owing = [o for o in state.ledger if o.owes is not None and not o.set_aside]
    found: list[Open] = []
    for remedy in dict.fromkeys(o.owes for o in owing):
        queue = [o for o in owing if o.owes == remedy]
        queue = queue if obliging else sorted(queue, key=lambda o: o.due)
        found += [o for i, o in enumerate(queue)
                  if i >= state.held(o.owes or "") + _coming(state, world, o.owes or "", o.due) and is_customer(world, o.visit)]
    return found


def let_go(state: State, world: World, obliging: bool) -> LetItGo | None:
    """A `LetItGo` the engine accepts now for the first squeezed pool promise whose remedy can no longer be finished by
    its due day."""
    for o in squeezed(state, world, obliging):
        shelf = take(state, ((o.owes or "", state.held(o.owes or "")),)) if state.held(o.owes or "") else state
        if finish_refusal(shelf, world, o.due, o.owes or "") is not None and _accepted(state, world, LetItGo(o.visit)):
            return LetItGo(o.visit)
    return None


def _accepted(state: State, world: World, command: LetItGo) -> bool:
    try:
        applied(state, command, world)
    except Refused:
        return False
    return True


def letting_go[L](player: Callable[[State, L, World, random.Random], Command], obliging: bool) -> Callable[[State, L, World, random.Random], Command]:
    """`player`, except that it first lets go a pool promise a squeeze leaves it unable to finish (`let_go`). Asked once
    per day, slot, hours left, shelf and ledger: nothing else it reads moves between the steps that keep those."""
    asked: dict[tuple[int, str, int, tuple[tuple[str, int], ...], tuple[Open, ...]], LetItGo | None] = {}

    @functools.wraps(player)
    def chooser(state: State, library: L, world: World, rng: random.Random) -> Command:
        key = (state.day, state.slot.value, state.hours_left, state.stock, state.ledger)
        if key not in asked:
            asked.clear()
            asked[key] = let_go(state, world, obliging)
        command = asked[key]
        return command if command is not None else player(state, library, world, rng)
    return chooser
