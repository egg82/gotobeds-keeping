"""Letting an open commission go now (docs/decisions/days.md, "Every played day is worth playing"): it settles as its lapse
would, only sooner.

`LetItGo(visit)`: a commission on the ledger lapses as a missed date does (`lapse.py`: result `"none"`, and work promised on
it is a promise broken, the same trust cost), except that an ordinary customer's promise records `"let_go"`; one whose reply has `stays_until` also ends its stay (`back_room/call.py`,
`end_stay`), so its object is not offered back. A lapsed commission that stays, listed on the night work, is let go the same
way and costs nothing more, its lapse having settled that. Free, in any slot. Refused: `not_here` (`visit` is neither open on the
ledger away from the counter nor a stay), `already_set_aside` (its remedy is set aside, so it never lapses)."""

from ...back_room.call import end_stay, stayed, stays_until
from ...commands import LetItGo
from ...errors import Refused
from ...state import State
from ...world import World
from ..order import counter
from ..customers import is_customer
from .lapse import lapse


def let_it_go(state: State, world: World, command: LetItGo) -> State:
    entry = next((o for o in state.ledger if o.visit == command.visit), None)
    if entry is not None and counter(state, world) != command.visit:
        if entry.set_aside:
            raise Refused("already_set_aside")
        after = lapse(state, world, (entry,), "let_go" if entry.promised and is_customer(world, entry.visit) else "none")
        return after if stays_until(world, entry) is None else end_stay(after, entry.visit)
    if entry is None and any(o.visit == command.visit for o in stayed(state, world)):
        return end_stay(state, command.visit)
    raise Refused("not_here")
