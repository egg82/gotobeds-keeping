"""Turning an offer down (the design doc, "Commissions": declining is always allowed and costs a small, named echo;
docs/decisions/counter.md, "Declining is a verb on every offer").

An offer is a visit that asks for work (`Visit.is_offer`): a diagnosis visit with a `due_in_days`, or an ask visit whose
picks owe work (one that only makes up an everyday bottle is let go, not declined).
`is_offer(world, beat)` says whether a beat is one.

`Decline(visit)`: turns down `visit`, the offer at the counter or a commission on the ledger not yet promised. Free, in
any slot. It leaves the ledger, records `"declined"` as its result, and its `hangs` rings go on the wall as letting it
go would hang them; if it was at the counter its beat goes behind the player. It moves no trust and owes nothing: the
cost is the echo, a later line in content keyed on the result (a `when` naming the visit in state `"declined"`).
Refused: `not_here` (`visit` is neither an offer at the counter nor open on the ledger), then `already_owed` (work for
it was promised). Naming a scene whose want stands turns the want down instead (`wants.py`)."""

from dataclasses import replace

from ..back_room.wall import hang
from ..commands import Decline
from ..errors import Refused
from ..state import State
from ..world import World
from .order import behind, counter
from .visits import meet, visit_of
from .wants import turn_down

DECLINED = "declined"
"""The result a declined offer records, which its echo's `when` names."""


def is_offer(world: World, beat: str) -> bool:
    """`beat` is an offer: a diagnosis visit that opens a commission, or an ask visit whose picks owe work."""
    visit = visit_of(world, beat)
    return visit is not None and visit.is_offer


def decline(state: State, world: World, command: Decline) -> State:
    if command.visit in state.wants:
        return turn_down(state, command.visit)
    visit = visit_of(world, command.visit)
    at_counter = counter(state, world) == command.visit
    opened = next((o for o in state.ledger if o.visit == command.visit), None)
    if visit is None or not is_offer(world, visit.id) or (not at_counter and opened is None):
        raise Refused("not_here")
    if opened is not None and opened.promised:
        raise Refused("already_owed")
    after = meet(hang(state, world, visit), world, visit.id) if at_counter else state
    after = replace(after, ledger=tuple(o for o in after.ledger if o.visit != visit.id),
                    results=(*after.results, (visit.id, DECLINED)))
    return behind(after, state, world) if at_counter else after
