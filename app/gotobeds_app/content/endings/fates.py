"""The checks on an ending's `fates` (`engine/content/model_endings.py`), which `check_endings` runs per ending:
`unknown_id` at `<where>.fates[i].patron` for no villager and `not_patron` there for one who is not a patron;
`duplicate_id` at `<where>.fates[i]` for a patron with a second fate; and, at `.met[j].beat`, `unknown_id` for no visit and `not_patrons_visit` for a visit that is neither the patron's nor
credited to them. That every patron has a fate, each met by at least two visits, is a test on the shipped content
(`tests/ending_contract/test_all_right.py`)."""

from collections.abc import Iterator

from ...engine import Content, EndingType
from ..problem import Problem


def check_fates(content: Content, e: EndingType, where: str) -> Iterator[Problem]:
    roles = {v.id: v.role for v in content.villagers}
    visits = {v.id: v for v in content.visits}
    seen: set[str] = set()
    for i, fate in enumerate(e.fates):
        at = f"{where}.fates[{i}]"
        if fate.patron not in roles:
            yield Problem(f"{at}.patron", "unknown_id")
        elif roles[fate.patron] != "patron":
            yield Problem(f"{at}.patron", "not_patron")
        if fate.patron in seen:
            yield Problem(at, "duplicate_id")
        seen.add(fate.patron)
        for j, w in enumerate(fate.met):
            visit = visits.get(w.beat or "")
            if visit is None:
                yield Problem(f"{at}.met[{j}].beat", "unknown_id")
            elif fate.patron not in {visit.villager, *(r.credits for r in visit.on_outcome.values())}:
                yield Problem(f"{at}.met[{j}].beat", "not_patrons_visit")
