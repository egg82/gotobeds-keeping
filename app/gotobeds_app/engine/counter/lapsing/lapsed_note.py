"""The notes of ordinary customers' promises that lapsed, still on the wall (docs/decisions/counter.md, "A lapsed promise
keeps its note, marked"): each from the moment its due day is over through the first played day after it. Read from
`State.let_down` and what was promised (`standing/lapsed.py`), so nothing new is stored."""

from dataclasses import dataclass

from ...endings.after import frozen
from ...standing.lapsed import lapsed_promise
from ...state import State
from ...world import World


@dataclass(frozen=True)
class LapsedNote:
    visit: str
    remedy: str
    due: int


def _last_day(world: World, due: int) -> int:
    """The first played day after `due`; the day after it when content has none."""
    return next((d.day for d in world.content.days.played if d.day > due), due + 1)


def lapsed_notes(state: State, world: World) -> tuple[LapsedNote, ...]:
    """The lapsed promises whose note is up today, in the order they lapsed; none once an ending is fixed."""
    if frozen(state):
        return ()
    out: list[LapsedNote] = []
    for visit, result, due in state.let_down:
        if result != "none" or state.day > _last_day(world, due):
            continue
        outcome = lapsed_promise(state, world, visit)
        remedy = None if outcome is None else world.content.visit_by_id[visit].on_outcome[outcome].hands_over
        if remedy is not None:
            out.append(LapsedNote(visit, remedy, due))
    return tuple(out)
