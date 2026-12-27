"""An ordinary customer's promise that lapsed, as its note stays on the wall (docs/decisions/counter.md, "A lapsed promise
keeps its note, marked")."""

from pydantic import BaseModel

from .... import engine
from ....engine.counter.lapsing.lapsed_note import lapsed_notes
from ...day_views import DayView, day_at
from ..items import CounterRemedyView, PersonView, person


class LapsedNoteView(BaseModel):
    """A promise that lapsed: up from the end of its due day through the first played day after it. It is off the ledger
    and offers nothing."""

    visit: str
    villager: PersonView
    remedy: CounterRemedyView
    """The remedy that was promised."""
    due: DayView
    """The day it was due."""


def lapsed_view(state: engine.State, world: engine.World) -> list[LapsedNoteView]:
    names = {r.id: r.name for r in world.content.remedies}
    return [LapsedNoteView(visit=n.visit, villager=person(world.content, world.content.visit_by_id[n.visit].villager),
                           remedy=CounterRemedyView(id=n.remedy, name=names[n.remedy]), due=day_at(state, world, n.due))
            for n in lapsed_notes(state, world)]
