"""Staying up (docs/decisions/workings.md, "What the workings cost, and why each cost bites"): a night without sleep
buys another night's hours, paid by tomorrow's morning, slept through as a releasing's is (`State.slept`; `release.py`).

`StayUp()`: refusals, in order: `not_night`, `slot_closed` (the night is shut), `already_asleep` (tomorrow's morning is
already slept through: one stay-up a night, and none after a releasing, nor a releasing after a stay-up), `no_work_tonight`
(nothing owed but a releasing, and no slack, can be done tonight, even with the hours it buys: `doable.py`). Otherwise the night gains `NIGHT_WORK_HOURS`
hours, so a second working fits, and tomorrow's morning is shut, passing on its own with its beats coming in the
afternoon.

`stay_up_offer(state, world)` is the commit preview the page shows before the player chooses: the hours it buys, the
morning it costs, who that morning would have brought, and why `StayUp` would be refused. None outside the night, and on
a night with nothing to do tonight, where staying up is no choice to offer."""

from dataclasses import dataclass

from ..counter.order import placed
from ..day import Slot
from ..errors import Refused
from ..slots import is_shut
from ..state import State, replace
from ..world import World
from .doable import doable_tonight
from .night import NIGHT_WORK_HOURS
from ..endings.after import frozen


@dataclass(frozen=True)
class StayUpOffer:
    hours: int
    """The hours of work it buys."""
    sleeps: int
    """The day whose morning it costs: always tomorrow."""
    later: tuple[str, ...]
    """The beats content places in that morning, in order: they come in its afternoon instead."""
    refused: str | None
    """Why `StayUp` would be refused, or None."""


NO_WORK = "no_work_tonight"


def _refusal(state: State, world: World) -> str | None:
    if state.slot is not Slot.NIGHT:
        return "not_night"
    if is_shut(state, world, state.day, state.slot):
        return "slot_closed"
    if state.day + 1 in state.slept:
        return "already_asleep"
    if not doable_tonight(state, world):
        return NO_WORK
    return None


def stay_up_offer(state: State, world: World) -> StayUpOffer | None:
    if frozen(state):
        return None
    if state.slot is not Slot.NIGHT:
        return None
    refused = _refusal(state, world)
    if refused == NO_WORK:
        return None
    return StayUpOffer(NIGHT_WORK_HOURS, state.day + 1, placed(world, state.day + 1, Slot.MORNING), refused)


def stay_up(state: State, world: World) -> State:
    refusal = _refusal(state, world)
    if refusal is not None:
        raise Refused(refusal)
    return replace(state, hours_left=state.hours_left + NIGHT_WORK_HOURS, slept=(*state.slept, state.day + 1))
