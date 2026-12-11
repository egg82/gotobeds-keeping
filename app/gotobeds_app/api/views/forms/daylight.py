"""A daylight form a pick performs, as the page names it."""
from pydantic import BaseModel

from .... import engine


class DaylightView(BaseModel):
    """A daylight form a pick performs."""

    kind: str
    """The form's kind: which surface the page opens (`"bottle"`)."""
    case: str
    """The case the form plays."""
    first: bool
    """No form of this kind is done yet: its guided First plays on this case (`engine.first_daylight`)."""


def daylight_view(state: engine.State, world: engine.World, visit: engine.Visit, outcome: str) -> DaylightView | None:
    reply = visit.on_outcome.get(outcome)
    form = None if reply is None else reply.daylight
    if form is None:
        return None
    return DaylightView(kind=form.kind, case=form.case, first=engine.first_daylight(state, world, form.kind))
