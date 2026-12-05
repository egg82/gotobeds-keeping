"""A case's record on its villager's grimoire page (docs/decisions/grimoire.md, "A case is recorded on its villager's
page"): built from the visit's result, what was named and given (`State.diagnosed`), the entry's authored `went` and the
words every record shares (`Grimoire.record`)."""

from collections.abc import Callable

from pydantic import BaseModel

from ... import engine

Named = Callable[[str, str, str], tuple[str | None, str | None]]
"""(case id, condition id, remedy id) to the condition's name and the remedy's `did` phrase (`Services.named`)."""


class CaseRecordView(BaseModel):
    """What a diagnosis came to, under the entry's `text` (what was asked)."""

    lines: list[str]
    """The record's lines in order, in the shopkeeper's hand, all from content: the condition named, what was done,
    how it went, and a line when it met the real trouble; or, for a case never seen to (it lapsed, was let go or turned
    down, or its owed work lapsed), that line alone."""


def case_record(state: engine.State, world: engine.World, named: Named, entry: engine.Entry) -> CaseRecordView | None:
    """The record `entry` keeps once its visit has a result; None for any other entry, or when content has no record
    words (the content checks require them once any record exists)."""
    words = world.content.grimoire.record
    if not isinstance(entry.learned, engine.Concluded) or words is None:
        return None
    visit_id = entry.learned.visit
    result = next((r for b, r in reversed(state.results) if b == visit_id), None)
    visit = next((v for v in world.content.visits if v.id == visit_id), None)
    served = next(((c, r) for v, c, r in reversed(state.diagnosed) if v == visit_id), None)
    if result is None or result == "none" or served is None or visit is None or visit.case is None:
        return CaseRecordView(lines=[words.not_seen_to])
    reply = visit.on_outcome.get(result)
    found, did = named(visit.case, *served)
    lines = [None if found is None else f"{words.found} {found}", did, dict(entry.went).get(result),
             words.real_trouble if reply is not None and reply.meets == "real_problem" else None]
    return CaseRecordView(lines=[x for x in lines if x is not None])
