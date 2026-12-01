"""A case's record on its villager's grimoire page (docs/decisions.md, "A case is recorded on its villager's page"):
built from the visit's result, what was named and given (`State.diagnosed`) and the entry's authored `went`."""

from collections.abc import Callable

from pydantic import BaseModel

from ... import engine

Named = Callable[[str, str, str], tuple[str | None, str | None]]
"""(case id, condition id, remedy id) to the names the case's public table gives them (`Services.named`)."""


class CaseRecordView(BaseModel):
    """What a diagnosis came to. The entry's `text` is what was asked; this is the rest."""

    seen_to: bool
    """False when the visit was never served (it lapsed, was let go or turned down) or its owed work lapsed: the record
    says "not seen to", and every field below is None or false."""
    found: str | None
    """The name of the condition the shopkeeper named."""
    gave: str | None
    """The name of the remedy given."""
    went: str | None
    """How it went, as written for the outcome it came to."""
    real_trouble: bool
    """It met the visitor's real trouble rather than what they asked for (that outcome's reply `meets` it)."""


NOT_SEEN_TO = CaseRecordView(seen_to=False, found=None, gave=None, went=None, real_trouble=False)


def case_record(state: engine.State, world: engine.World, named: Named, entry: engine.Entry) -> CaseRecordView | None:
    """The record `entry` keeps once its visit has a result; None for any other entry."""
    if not isinstance(entry.learned, engine.Concluded):
        return None
    visit_id = entry.learned.visit
    result = next((r for b, r in reversed(state.results) if b == visit_id), None)
    visit = next((v for v in world.content.visits if v.id == visit_id), None)
    served = next(((c, r) for v, c, r in reversed(state.diagnosed) if v == visit_id), None)
    if result is None or result == "none" or served is None or visit is None or visit.case is None:
        return NOT_SEEN_TO
    reply = visit.on_outcome.get(result)
    found, gave = named(visit.case, *served)
    return CaseRecordView(seen_to=True, found=found, gave=gave, went=dict(entry.went).get(result),
                          real_trouble=reply is not None and reply.meets == "real_problem")
