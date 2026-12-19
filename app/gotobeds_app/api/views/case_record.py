"""A case's record on its villager's grimoire page (docs/decisions/grimoire.md, "A case is recorded on its villager's
page"): built from the visit's result, what was named and given (`State.diagnosed`), the entry's authored `went` and the
words every record shares (`Grimoire.record`)."""

from collections.abc import Callable

from pydantic import BaseModel

from ... import engine
from ..day_views import DayView, day_at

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
    if result == "let_go":
        return CaseRecordView(lines=[words.let_go])
    if result is None or result in _UNSEEN or served is None or visit is None or visit.case is None:
        return CaseRecordView(lines=[words.not_seen_to])
    reply = visit.on_outcome.get(result)
    found, did = named(visit.case, *served)
    misread = misread_line(world, visit.case, served[0], found)
    meets = reply is not None and reply.meets == "real_problem"
    lines = [None if found is None else f"{words.found} {found}", misread, did, dict(entry.went).get(result),
             words.real_trouble if meets and misread is None else None]
    return CaseRecordView(lines=[x for x in lines if x is not None])


_UNSEEN = ("none", "let_go", "left")
"""The results a visit ends on without a remedy given: lapsed, let go or turned away."""


def _evidenced(state: engine.State, world: engine.World, entry: engine.Entry) -> bool:
    """`entry`'s visit was seen to: its last result is a remedy's outcome given (not lapsed, let go or turned away) and
    what was named and given is on `State.diagnosed`."""
    if not isinstance(entry.learned, engine.Concluded):
        return False
    visit = entry.learned.visit
    result = next((r for b, r in reversed(state.results) if b == visit), None)
    return result is not None and result not in _UNSEEN and any(v == visit for v, _, _ in state.diagnosed)


def misread_line(world: engine.World, case_id: str, condition: str, found: str | None) -> str | None:
    """The line naming the rows the served `condition` shows the other way from the customer's truth (`Diagnosis.misread`);
    None for a condition the truth leaves standing, or one whose name is unknown."""
    rows = world.cases[case_id].misread(condition)
    words = world.content.grimoire.record
    if not rows or found is None or words is None:
        return None
    said = {"yes": words.yes, "no": words.no}
    if len(rows) == 1:
        [row] = rows
        ring = next((r.name for r in world.content.rings if r.id == row.ring), None)
        template, fields = (words.misread_one, {}) if ring is None else (words.misread_ring, {"ring": ring})
        return template.format(row=row.name, truth=said[row.truth], condition=found, has=said[row.has], **fields)
    first, second = rows[:2]
    return words.misread_two.format(row1=first.name, truth1=said[first.truth], row2=second.name, truth2=said[second.truth],
                                    condition=found)


class FamilyRecordView(BaseModel):
    """A case family's last record in the grimoire, drawn under the feature it is the evidence for."""

    asked: str | None
    """What was asked, as the record's entry says it; None while nothing of the family has been written down."""
    written: DayView | None
    """The day the record was written; None with `asked`."""
    record: CaseRecordView | None
    """What it came to, as the villager's page shows it; None with `asked`."""


def family_record(state: engine.State, world: engine.World, named: Named, family: str) -> FamilyRecordView:
    """The record of the visit of `family` (the line its requests open on) written last on this save that was seen to
    (`_evidenced`), else the one written last, or an empty view while there is none."""
    visits = {v.id for v in world.content.visits if v.kind == "diagnosis" and v.request[0] == family}
    entries = {e.id: e for e in world.content.grimoire.entries
               if isinstance(e.learned, engine.Concluded) and e.learned.visit in visits}
    written = [(e, day) for e, day in reversed(state.learned) if e in entries]
    last = next((w for w in written if _evidenced(state, world, entries[w[0]])), written[0] if written else None)
    if last is None:
        return FamilyRecordView(asked=None, written=None, record=None)
    entry = entries[last[0]]
    return FamilyRecordView(asked=entry.text, written=day_at(state, world, last[1]),
                            record=case_record(state, world, named, entry))
