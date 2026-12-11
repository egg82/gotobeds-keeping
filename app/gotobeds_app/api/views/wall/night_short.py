"""Why an ask's night work can't be taken tonight (`engine/counter/visits.py`, `night_too_short`): the hours a working
needs and the hours tonight has left, so the page says it where the picks would have been, as it says the seal."""

from pydantic import BaseModel

from .... import engine


class NightShortView(BaseModel):
    """Tonight is the last open night before the visit's work falls due, and it has fewer hours left than a working
    takes, with no stay-up to add them."""

    need: int
    """The hours a night's working takes."""
    left: int
    """The hours tonight has left."""


def fits(state: engine.State, world: engine.World, visit: engine.Visit, reply: engine.Reply | None) -> bool:
    """`reply` owes no night's work, or its work fits a night before the visit falls due."""
    return reply is None or not reply.at_night or engine.night_fits(state, world, engine.due_of(state, world, visit), reply)


def night_short(state: engine.State, world: engine.World, visit: engine.Visit) -> NightShortView | None:
    """Set when some reply of `visit` owes night work an open night is left for but tonight's hours can't fit."""
    night = [r for r in visit.on_outcome.values() if r.at_night]
    if not night or not engine.night_open(state, world, engine.due_of(state, world, visit)):
        return None
    if all(fits(state, world, visit, r) for r in night):
        return None
    return NightShortView(need=engine.NIGHT_WORK_HOURS, left=state.hours_left)
