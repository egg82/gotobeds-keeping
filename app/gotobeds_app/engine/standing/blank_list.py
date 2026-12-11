"""Ebba's list headed "if nobody minded" (docs/systems/engine.md, "Grimoire"; docs/decisions/marsh.md, "A name on Ebba's list
is written once, and the water mark moves"): one blank line for each patron holding on too hard, then the shopkeeper's
own. Derived from the save, never stored.

A name is a grimoire entry `about` a patron's line (`{"list": patron}`), written once like any entry
(`standing/known.py`) when its `learned` holds: the beat where that patron lets go without forgetting. A patron may have
several such entries, one per way of letting go; the first written is their name. Names fill the lines in the order
they were written, so whoever lets go first is on the first line. The last line is the shopkeeper's, an entry about
`{"list": "you"}` (`YOURS`) written in the save's own name; only Everyone else is all right writes it, on the morning
the causeway is empty. It is not a patron's name, so the readings of how many names are written never count it."""

from dataclasses import dataclass

from ..content import YOURS, Entry, When
from ..passing.kept import Kept
from ..state import State
from ..world import World


@dataclass(frozen=True)
class ListName:
    patron: str
    entry: str
    """The entry that wrote it; its text is the name as the shopkeeper wrote it."""
    day: int


def list_lines(world: World) -> int:
    """How many lines the list has: one per patron, and the shopkeeper's."""
    return sum(1 for v in world.content.villagers if v.role == "patron") + 1


def entries(world: World) -> tuple[Entry, ...]:
    """Every entry that writes a name on the list, in data order."""
    return tuple(e for e in world.content.grimoire.entries if e.about[0] == "list")


def list_names(state: State, world: World) -> tuple[ListName, ...]:
    """The patrons' names written, one per patron, in the order written. Kept per state (`passing/kept.py`): the
    Assessor's ladder and the marsh's hold read the days they were written for every day they look at."""
    kept = _names_kept.of(state, world)
    if None not in kept:
        kept[None] = _list_names(state, world)
    return kept[None]


_names_kept = Kept[None, tuple[ListName, ...]]()


def _list_names(state: State, world: World) -> tuple[ListName, ...]:
    on_list = {e.id: e.about[1] for e in entries(world) if e.about[1] != YOURS}
    out: dict[str, ListName] = {}
    for entry, day in state.learned:
        patron = on_list.get(entry)
        if patron is not None and patron not in out:
            out[patron] = ListName(patron, entry, day)
    return tuple(out.values())


def releasing_wrote(world: World, name: ListName) -> bool:
    """The name was written by a releasing in the back room: its entry is learned on the outcome of an unthreading case, so
    the working says the line itself (`api/views/said.py`) and no closing does (`counter/idle.py`)."""
    entry = next(e for e in entries(world) if e.id == name.entry)
    learned = entry.learned
    outcomes = {case.outcome for case in world.releases.values()}
    return isinstance(learned, When) and learned.beat is not None and all(s in outcomes for s in learned.states)


def full_name_of(world: World, name: ListName) -> str:
    """The full name of the patron the written name is, as their villager data has it."""
    return next(v.name for v in world.content.villagers if v.id == name.patron)


def yours_written(state: State, world: World) -> int | None:
    """The day the shopkeeper wrote their own name on the last line; None while it is blank."""
    yours = {e.id for e in entries(world) if e.about[1] == YOURS}
    return next((day for entry, day in state.learned if entry in yours), None)


def written_on(state: State, world: World) -> frozenset[int]:
    """The days a name was written: the water mark's reading after each moves (`marsh/hold.py`). Kept per state, as
    `list_names` is."""
    kept = _days_kept.of(state, world)
    if None not in kept:
        kept[None] = frozenset(n.day for n in list_names(state, world))
    return kept[None]


_days_kept = Kept[None, frozenset[int]]()
