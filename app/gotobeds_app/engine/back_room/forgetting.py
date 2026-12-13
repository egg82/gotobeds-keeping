"""Forgetting at the hearth (docs/decisions/workings.md, "What the workings cost, and why each cost bites"): a
commission owed a forgetting (`Open.forgets`) is done at night by burning the asker's bundle, which takes the whole
night and costs the shopkeeper one memory of their own for each herb burnt (story bible, Magic rules, rule 2), spent by
rule (`standing/costs.py`, `memories_at_stake`).

`Burn(visit, light, wet, cut)`: refusals, in order: `no_forgetting` (no commission for `visit` is owed a forgetting),
then as `Thread` is refused before the ring is read (`not_night`, `slot_closed`, `not_enough_hours`),
`too_few_memories` (even the fewest memories the case can be done for are more than the recipes the shopkeeper has
made), `not_in_stock` (a herb-bed plant bound into the bundle is not held: `Forgetting.binds`), then the case's own codes (`world.World`'s `Forgetting.burn`; `unforgotten` when the plan does not forget, so
the player tries again for nothing), then `too_few_memories` for a plan burning more herbs than there are memories to
pay with. When it forgets: the night's hours are spent; one of each plant the bundle binds leaves stock; a memory is spent for each herb burnt, the forgetting recorded
once on `State.workings`; the commission leaves the ledger recording the case's `outcome` id as the visit's result; the
visit concludes as a threading's does (`counter/visits.py`, `concluded`); and the term taken for it is paid
(`counter/terms.py`). A forgetting writes no name on Ebba's list: the list is for letting go without forgetting, and
the content checks refuse a list entry keyed on a forgetting's outcome.

`forget_work(state, world)` lists every commission owed a forgetting, in ledger order, with its hours, the fewest
memories it can cost, the labels memories spent now would blank in the order spent (a plan burning k herbs blanks the
first k: `memories_at_stake`, the function `Burn` pays with), and why `Burn` would be refused before the bundle is lit.
It is the listing the page offers and the burn's commit preview: what it shows is what `Burn` does."""

from dataclasses import dataclass

from ..commands import Burn
from ..counter import terms
from ..counter.visits import concluded, visit_of
from ..errors import Refused
from ..standing.costs import forget, memories_at_stake, too_few_memories
from ..state import Open, State, replace
from ..stock import counted, take
from ..world import World
from .night import NIGHT_WORK_HOURS, spend_night
from ..endings.after import frozen


@dataclass(frozen=True)
class ForgetWork:
    visit: str
    forgetting: str
    """The forgetting case to play."""
    due: int
    hours: int
    fewest: int
    """The fewest memories the case can be done for."""
    blanks: tuple[str, ...]
    """The recipes memories spent tonight would blank, in the order spent; as many as the case has herbs, or fewer
    when fewer recipes have been made."""
    refused: str | None
    """Why `Burn` would be refused before the bundle is lit, or None."""


def _owed(state: State, visit: str) -> Open | None:
    return next((o for o in state.ledger if o.visit == visit and o.forgets is not None), None)


def _start(state: State, world: World, visit: str) -> tuple[Open, State]:
    entry = _owed(state, visit)
    if entry is None:
        raise Refused("no_forgetting")
    after = spend_night(state, world)
    case = world.forgettings[entry.forgets or ""]
    if too_few_memories(state, case.fewest):
        raise Refused("too_few_memories")
    return entry, take(after, counted(case.binds))


def _refusal(state: State, world: World, visit: str) -> str | None:
    try:
        _start(state, world, visit)
    except Refused as refused:
        return refused.reason
    return None


def forget_work(state: State, world: World) -> tuple[ForgetWork, ...]:
    if frozen(state):
        return ()
    out: list[ForgetWork] = []
    for o in state.ledger:
        if o.forgets is None:
            continue
        case = world.forgettings[o.forgets]
        out.append(ForgetWork(o.visit, o.forgets, o.due, NIGHT_WORK_HOURS, case.fewest,
                              memories_at_stake(state, case.herbs), _refusal(state, world, o.visit)))
    return tuple(out)


def burn(state: State, world: World, command: Burn) -> State:
    entry, after = _start(state, world, command.visit)
    done = world.forgettings[entry.forgets or ""].burn(command.light, command.wet, command.cut)
    if too_few_memories(state, done.memories):
        raise Refused("too_few_memories")
    after = forget(after, done.memories)
    visit = visit_of(world, entry.visit)
    if visit is not None and entry.outcome is not None:
        after = concluded(after, world, visit, visit.on_outcome[entry.outcome])
    after = terms.pay(after, world, entry)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, done.outcome)))
