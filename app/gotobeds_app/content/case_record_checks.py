"""The checks on case records: the grimoire entries `learned` `{"case": visit}` (the reasons: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine import Concluded, Content, Entry
from .problem import Problem


def check_case_records(content: Content) -> Iterator[Problem]:
    """Each entry's record, in data order; then, once the grimoire has any record, each diagnosis visit with none."""
    recorded: set[str] = set()
    for i, e in enumerate(content.grimoire.entries):
        where = f"grimoire.entries[{i}]"
        if isinstance(e.learned, Concluded):
            yield from _record(content, where, e, e.learned.visit in recorded)
            recorded.add(e.learned.visit)
        elif e.went:
            yield Problem(f"{where}.went", "went_without_case")
    if recorded:
        yield from (Problem(f"visits[{i}]", "missing_record") for i, v in enumerate(content.visits)
                    if v.kind == "diagnosis" and v.id not in recorded)


def _record(content: Content, where: str, e: Entry, again: bool) -> Iterator[Problem]:
    """A record is the shopkeeper's fact on its visit's villager's page, one per visit, saying how every outcome went."""
    visit = next((v for v in content.visits if isinstance(e.learned, Concluded) and v.id == e.learned.visit), None)
    if visit is None or visit.kind != "diagnosis":
        yield Problem(f"{where}.learned.case", "unknown_id" if visit is None else "not_diagnosis")
        return
    if again:
        yield Problem(f"{where}.learned.case", "duplicate_record")
    if e.about != ("villager", visit.villager):
        yield Problem(f"{where}.about", "wrong_page")
    if e.hand != "mine" or e.kind != "fact":
        yield Problem(f"{where}.hand" if e.hand != "mine" else f"{where}.kind", "bad_value")
    went = [k for k, _ in e.went]
    yield from (Problem(f"{where}.went", "missing_outcome", (o,)) for o in visit.on_outcome if o not in went)
    yield from (Problem(f"{where}.went.{k}", "unknown_outcome") for k in went if k not in visit.on_outcome)

