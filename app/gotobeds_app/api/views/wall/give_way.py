"""What a ring's give-way choice costs, beside each remedy of the case that offers it (docs/decisions/counter.md, "A
choice shows what each way costs"): letting a ring give way is free and falls on its own day, releasing is owed a night
by the commission's day. The server works out the days; the page only words them."""

from typing import Literal

from pydantic import BaseModel

from .... import engine
from ...day_views import DayView, day_at


class WayCostView(BaseModel):
    remedy: str
    """The case's remedy id: what `serve` names as `remedy`."""
    kind: Literal["lapse", "release"]
    """`lapse`: the serve concludes at once and the ring gives way by its own date. `release`: the serve leaves a
    releasing owed, done at night."""
    day: DayView
    """With `lapse`: the day the ring gives way, as that day begins. With `release`: the last day the releasing may be
    done."""


class WayRingView(BaseModel):
    """A ring the choice is about whose last renewable night falls in the week strip's week."""

    ring: str
    subject: str
    """The ring named mid-sentence as a whole phrase ("the ferryman's keeping"): the page uses it as it stands."""
    by: DayView
    """Its last renewable night: kept, it must be tied again by then."""


class GiveWayView(BaseModel):
    """A diagnosis visit whose remedies let a ring give way or release it."""

    first: bool
    """No visit with such a choice has been served yet in this save: the page says what the choice means, once."""
    costs: list[WayCostView]
    """In the case's remedy order; a remedy that is neither is left out."""
    rings: list[WayRingView]
    """The rings the choice is about, in the order the costs first name them, whose last renewable night falls in the week
    strip's week: the grid's foot says each must be tied again by then unless it is let go, before any row is chosen."""


def give_way_view(state: engine.State, world: engine.World, visit: engine.Visit) -> GiveWayView | None:
    case = world.cases.get(visit.case or "")
    if case is None or not any(r.lapses is not None for r in visit.on_outcome.values()):
        return None
    replies = [(remedy, reply) for remedy, outcome in case.outcomes().items() if (reply := visit.on_outcome.get(outcome)) is not None]
    costs: list[WayCostView] = []
    for remedy, reply in replies:
        if reply.lapses is not None:
            through = engine.holds_through(world, engine.hanging(state, world, reply.lapses))
            if through is not None:
                costs.append(WayCostView(remedy=remedy, kind="lapse", day=day_at(state, world, through + 1)))
        elif reply.releases is not None:
            costs.append(WayCostView(remedy=remedy, kind="release", day=day_at(state, world, engine.due_of(state, world, visit))))
    served = {v for v, _, _ in state.diagnosed}
    first = not any(v.id in served and any(r.lapses is not None for r in v.on_outcome.values()) for v in world.content.visits)
    return GiveWayView(first=first, costs=costs, rings=_rings(state, world, [reply for _, reply in replies]))


def _rings(state: engine.State, world: engine.World, replies: list[engine.Reply]) -> list[WayRingView]:
    ids = [r.lapses if r.lapses is not None else world.releases[r.releases].ring if r.releases is not None else None
           for r in replies]
    rings = [(next(r for r in world.content.rings if r.id == i), engine.hanging(state, world, i)) for i in dict.fromkeys(ids) if i is not None]
    return [WayRingView(ring=ring.id, subject=ring.subject, by=day_at(state, world, through))
            for ring, hung in rings if engine.in_week(state, world, hung)
            and (through := engine.holds_through(world, hung)) is not None]
