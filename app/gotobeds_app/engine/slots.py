"""Entering and spending a slot: the two moves every command that touches hours or slots shares, and the calendar as the
save plays it."""

from collections.abc import Callable

from .calendar import DayFacts
from .day import ORDER, SLOT_HOURS, Slot
from .errors import Refused
from .marsh.assessor import sealed_nights
from .state import State, replace
from .world import World


def played_ending(state: State) -> str | None:
    """The id of the ending fixed on the save, which switches on the calendar's closures keyed to it; None before."""
    return None if state.ending is None else state.ending.id


def day_facts(state: State, world: World, day: int) -> DayFacts:
    """The calendar's facts for `day` as this save plays it, with the closures keyed to its ending switched on. Every
    day the page is shown comes through here, so a closed night it shows is one `is_shut` refuses."""
    return world.calendar.facts(day, played_ending(state))


def years_ahead(state: State, world: World, day: int) -> int:
    """How many game years after the save's today `day` falls (a game year is a calendar year): 0 for a day in today's
    year or an earlier one's, 1 from the next January on. The page words a date that is ahead as "next year"."""
    return max(0, world.calendar.date_of(day).year - world.calendar.date_of(state.day).year)


def is_shut(state: State, world: World, day: int, slot: Slot) -> bool:
    """No hours can be spent in `slot` on `day`: the calendar closes it (with the closures keyed to the ending fixed on
    the save), the shopkeeper sleeps through it (`State.asleep`), or it is a night the Assessor has sealed
    (`marsh/assessor.py`, as known on `state.day`). Every check of whether a slot is open to the player asks this, never
    the calendar alone."""
    return (world.calendar.is_closed(day, slot, played_ending(state)) or state.asleep(day, slot)
            or (slot is Slot.NIGHT and day in sealed_nights(state, world)))


def counter_room(state: State, world: World, due: int) -> list[tuple[int, int]]:
    """(day, hours) of each open front-counter slot with hours from now through `due`, in order."""
    counter = (Slot.MORNING, Slot.AFTERNOON)
    ahead = [(d, s) for d in range(state.day, due + 1) for s in counter
             if d > state.day or (state.slot in counter and ORDER.index(s) >= ORDER.index(state.slot))]
    room = [(d, state.hours_left if (d, s) == (state.day, state.slot) else SLOT_HOURS[s]) for d, s in ahead if not is_shut(state, world, d, s)]
    return [(d, h) for d, h in room if h > 0]


def counter_time_left(state: State, world: World, due: int, steps: tuple[int, ...] = (), make_barred: Callable[[int], bool] = lambda day: False) -> bool:
    """Hours enough for the cheapest finish of a counter remedy: the open front-counter hours from now through `due` take
    each of `steps` (a sourcing, then the make) whole in one slot, in order, as `spend` refuses an over-run, and the make,
    the last step, in a slot on a day `make_barred` does not bar (the book is away: `marsh/assessor.py`, `book_back`). With
    none left, work owing a counter remedy is refused `no_counter_time`, or `book_away` when every day with hours is
    barred (`supply/finish.py`, `finish_refusal`). With no steps, a slot with hours is enough."""
    room = counter_room(state, world, due)
    for i, step in enumerate(steps or (1,)):
        last = i == len(steps or (1,)) - 1
        fits = next((j for j, (d, h) in enumerate(room) if h >= step and not (last and steps and make_barred(d))), None)
        if fits is None:
            return False
        room = [(d, h - step if j == fits else h) for j, (d, h) in enumerate(room) if j >= fits]
        room = [(d, h) for d, h in room if h > 0]
    return True


def enter(state: State, world: World, day: int, slot: Slot) -> State:
    """`state` at the start of `slot` on `day`: its full hours, or none when the slot is shut, and no beat behind. In a
    front-room slot the shopkeeper is awake for, the return scene of each commission with a remedy set aside comes first,
    in ledger order (`counter/aside.py`)."""
    hours = 0 if is_shut(state, world, day, slot) else SLOT_HOURS[slot]
    return replace(state, day=day, slot=slot, hours_left=hours, beat=0, next_up=returning(state, world, day, slot))


def returning(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The return scenes that come first on entering `slot` on `day`: none at night or in a morning slept through."""
    if slot is Slot.NIGHT or state.asleep(day, slot):
        return ()
    visits = world.content.visit_by_id
    return tuple(r for o in state.ledger if o.set_aside and (r := visits[o.visit].returns) is not None)


def spend(state: State, world: World, hours: int) -> State:
    """A commitment of `hours`, refused in this order: Refused("bad_hours") below 1, Refused("slot_closed") when the
    slot is shut, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if is_shut(state, world, state.day, state.slot):
        raise Refused("slot_closed")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)
