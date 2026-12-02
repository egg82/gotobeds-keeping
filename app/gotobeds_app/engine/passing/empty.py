"""An empty slot passes on its own (docs/decisions.md, "Every played day is worth playing"). A slot is empty when no beat
is coming to the counter and the player could do nothing in it: no recipe `Make` would accept that makes a remedy the
ledger owes (a make nothing owes never holds a slot open), no owed remedy held to
hand over, no undiagnosed commission to serve, no night work `Thread` would start, no slack ring `Renew` would, no
releasing `Unthread` would, no calling back `CallBack` would, no forgetting `Burn` would, and no sourcing that `stops` the slot (`supply/source.py`: while work is open, on a played
day or for one that comes with a calendar event).

`passes(state, world)`: a morning the shopkeeper sleeps through always passes (`State.asleep`: nothing is done in it,
and its beats come in the afternoon). Otherwise the slot `state` has just entered is empty and is passed without play,
unless it lies past the last played day (content has run out, so there is nothing to pass to) or it is a morning with
anything on the ledger (while anything is open the game never passes a day; a wait stays the player's choice). Once an
ending is fixed the ledger is frozen and stops nothing (`endings/after.py`)."""

from ..back_room.call import call_work
from ..back_room.forgetting import forget_work
from ..back_room.night import night_work
from ..back_room.release import release_work
from ..back_room.renewal import renewals
from ..day import Slot
from ..endings.after import frozen
from ..make import makeable
from ..state import State
from ..counter.order import counter
from ..supply.source import stops
from ..world import World


def is_empty(state: State, world: World) -> bool:
    if counter(state, world) is not None:
        return False
    if any((o.owes is not None and state.held(o.owes) > 0) or not o.promised for o in state.ledger):
        return False
    owed = {o.owes for o in state.ledger if o.owes is not None}
    if any(r.makes in owed for r in makeable(state, world)) or stops(state, world):
        return False
    work = (*night_work(state, world), *renewals(state, world), *release_work(state, world), *call_work(state, world),
            *forget_work(state, world))
    return all(w.refused is not None for w in work)


def passes(state: State, world: World) -> bool:
    if state.asleep(state.day, state.slot):
        return True
    played = world.content.days.played
    if not played or state.day > played[-1].day:
        return False
    if state.slot is Slot.MORNING and state.ledger and not frozen(state):
        return False
    return is_empty(state, world)
