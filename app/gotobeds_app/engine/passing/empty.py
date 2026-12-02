"""An empty slot passes on its own (docs/decisions.md, "Every played day is worth playing"). A slot is empty when no beat
is coming to the counter and the player could do nothing in it that anything open is owed: no recipe `Make` would
accept whose remedy is owed (`owed_remedies`: making ahead never holds a slot, and a kept input makes nothing, `make.stopped`),
no want on the wall whose recipe `Make` would accept that no `EndSlot` has walked past (`holding`), no owed remedy held to
hand over whose villager has no return still to come (`returns`: a beat of theirs placed in a
later slot, up to the commission's due day, whose `when` holds; there the return hands it over, so the wall note's hand-
over is optional and holds nothing), no undiagnosed commission to serve, no night work `Thread` would start, no slack ring `Renew` would, no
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
from ..day import ORDER, Slot
from ..endings.after import frozen
from ..make import accepts, stopped
from ..state import Open, State
from ..counter.order import counter, slot_beats
from ..counter.wants import standing, walked_past
from .beat_state import comes
from ..supply.schedule import CERTAIN_DAYS, placed_on
from ..supply.source import stops
from ..world import World


def owed_remedies(state: State, world: World) -> frozenset[str]:
    """The remedies something open is owed: those more commissions on the ledger owe than the shop holds, and those a
    trade the calendar shows coming for certain (placed today or in the `CERTAIN_DAYS` after, its `when` holding, not yet
    gone) takes while the shop holds nothing it takes."""
    owing = {o.owes for o in state.ledger if o.owes is not None}
    owed = {r for r in owing if sum(o.owes == r for o in state.ledger) > state.held(r)}
    gone = {b for b, _ in state.results} | set(state.passed)
    traded = {r for d in range(state.day, state.day + CERTAIN_DAYS + 1) for v in placed_on(state, world, d)
              if v.kind == "trade" and v.id not in gone and not any(state.held(x) for x in v.wants) for r in v.wants}
    return frozenset(owed | traded)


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


def returns(state: State, world: World, entry: Open) -> bool:
    """The villager `entry` is owed by comes back for it: a beat of theirs (a visit of theirs, or a scene with them in
    its cast) placed in a slot after the current one, on a day up to the commission's due day, whose `when` holds."""
    villager = next(v.villager for v in world.content.visits if v.id == entry.visit)
    visits = {v.id: v.villager for v in world.content.visits}
    casts = {s.id: s.cast for s in world.content.scenes}
    later = [(d, s) for d in range(state.day, entry.due + 1) for s in ORDER if d > state.day or ORDER.index(s) > ORDER.index(state.slot)]
    return any((visits.get(b) == villager or villager in casts.get(b, ())) and comes(state, world, b)
               for d, s in later for b in slot_beats(state, world, d, s))


def is_empty(state: State, world: World) -> bool:
    if counter(state, world) is not None:
        return False
    if any((o.owes is not None and state.held(o.owes) > 0 and not returns(state, world, o)) or not o.promised
           for o in state.ledger):
        return False
    if owed_make(state, world) or holding(state, world) or stops(state, world):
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
