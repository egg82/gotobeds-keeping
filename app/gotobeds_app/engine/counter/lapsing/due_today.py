"""The promises that fall due today and could still be kept in this slot (docs/decisions/counter.md, "A promised remedy is
set aside, and collected"): what End asks about before it passes the slot. It asks the commands themselves (`SetAside`,
then `Make` for the promise), so what it says can be done is what the engine accepts, and changes nothing."""

from dataclasses import dataclass
from typing import Literal

from ...commands import Make, SetAside
from ...endings.after import frozen
from ...errors import Refused
from ...make import make
from ...state import Open, State
from ...supply.schedule import recipe_for
from ...world import World
from ..aside import set_aside


@dataclass(frozen=True)
class DueToday:
    visit: str
    remedy: str
    how: Literal["set_aside", "make"]
    """The command that sets the remedy aside now: `SetAside` when the shelf holds one, else `Make` for the promise."""


def _kept(state: State, world: World, entry: Open) -> tuple[Literal["set_aside", "make"], State] | None:
    """How the remedy `entry` owes can be set aside now, and the state after it; None when neither command is accepted."""
    try:
        return "set_aside", set_aside(state, world, SetAside(entry.visit))
    except Refused:
        pass
    recipe = recipe_for(world, entry.owes or "")
    if recipe is None:
        return None
    try:
        return "make", make(state, world, Make(recipe.id, entry.visit))
    except Refused:
        return None


def due_today(state: State, world: World) -> tuple[tuple[DueToday, ...], bool]:
    """Each promise due today with nothing set aside whose remedy one command could set aside now, in ledger order, each
    judged alone; and whether all of them could be, one after another."""
    if frozen(state):
        return (), True
    found = tuple(DueToday(o.visit, o.owes, kept[0]) for o in state.ledger
                  if o.owes is not None and not o.set_aside and o.due == state.day
                  and (kept := _kept(state, world, o)) is not None)
    after = state
    for one in found:
        kept = _kept(after, world, next(o for o in after.ledger if o.visit == one.visit))
        if kept is None:
            return found, False
        after = kept[1]
    return found, True
