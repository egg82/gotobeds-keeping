"""An empty slot passes on its own (docs/decisions/days.md, "Every played day is worth playing"). A slot is empty when
no beat is coming to the counter and the player could do nothing in it that anything open is owed: no recipe `Make`
would accept whose remedy is owed (`owed_make`: making ahead never holds a slot, and a kept input makes nothing,
`make.stopped`), no want on the wall whose recipe `Make` would accept that no `EndSlot` has walked past (`holding`),
no owed remedy held on the shelf that could be set aside for its commission (`counter/aside.py`; one already set aside
holds nothing, since its villager's return hands it over), no undiagnosed commission to serve, no night work `Thread` would start, no slack ring `Renew` would, no
releasing `Unthread` would, no calling back `CallBack` would, no forgetting `Burn` would, and no sourcing that `stops` the slot (`supply/source.py`: while work is open, on a played
day, for one that comes with a calendar event, or for the herb bed while what it brings would give owed work, a remedy's
recipe or a forgetting's bundle, what it is short of).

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
from ..make import accepts, stopped
from ..state import State
from ..counter.order import counter
from ..counter.wants import standing, walked_past
from ..supply.needs import owed_remedies
from ..supply.source import stops
from ..world import World


def owed_make(state: State, world: World) -> bool:
    """Some recipe `Make` would accept serves something open: it makes something (no kept input) and its remedy is owed
    (`owed_remedies`). A want holds its slot apart from this (`holding`). Whether `Make` accepts a recipe is asked last:
    it tries the make, and most recipes are ruled out without that."""
    owed = owed_remedies(state, world)
    return any(r.makes in owed and not stopped(world, r) and accepts(state, world, r) for r in world.content.recipes)


def holding(state: State, world: World) -> tuple[str, ...]:
    """The scenes whose want holds the slot: its recipe is one `Make` would accept now (made ahead or not, kept input or
    not: the want names it), and no `EndSlot` has walked past it (`counter/wants.py`)."""
    recipes = {r.id: r for r in world.content.recipes}
    return tuple(s for s, w in standing(state, world)
                 if not walked_past(state, s) and accepts(state, world, recipes[w.recipe]))


def wanted_now(state: State, world: World) -> frozenset[str]:
    """The recipes of the wants holding the slot (`holding`)."""
    held = holding(state, world)
    return frozenset(w.recipe for s, w in standing(state, world) if s in held)


def _nothing_to_do(state: State, world: World) -> bool:
    """Nothing is at the counter, on the ledger to act on, to make, or to work: all of `is_empty` but the sourcing."""
    if counter(state, world) is not None:
        return False
    if any((o.owes is not None and not o.set_aside and state.held(o.owes) > 0) or not o.promised for o in state.ledger):
        return False
    if owed_make(state, world) or holding(state, world):
        return False
    work = (*night_work(state, world), *renewals(state, world), *release_work(state, world), *call_work(state, world),
            *forget_work(state, world))
    return all(w.refused is not None for w in work)


def is_empty(state: State, world: World) -> bool:
    return _nothing_to_do(state, world) and not stops(state, world)


def only_sourcing(state: State, world: World) -> bool:
    """The slot is held by sourcing alone: nothing else in it can be done, and an End would leave it."""
    return _nothing_to_do(state, world) and stops(state, world)


def passes(state: State, world: World) -> bool:
    if state.asleep(state.day, state.slot):
        return True
    played = world.content.days.played
    if not played or state.day > played[-1].day:
        return False
    if state.slot is Slot.MORNING and state.ledger and not frozen(state):
        return False
    return is_empty(state, world)
