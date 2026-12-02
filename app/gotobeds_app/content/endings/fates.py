"""The checks on an ending's `fates` (`engine/content/model_endings.py`), which `check_endings` runs per ending:
`unknown_id` at `<where>.fates[i].patron` for no villager and `not_patron` there for one who is not a patron;
`duplicate_id` at `<where>.fates[i]` for a patron with a second fate; and, at `.met[j].beat`, `unknown_id` for no visit and `not_patrons_visit` for a visit that is neither the patron's nor
credited to them. That every patron has a fate, each met by at least two visits, is a test on the shipped content
(`tests/ending_contract/test_all_right.py`).

`check_fate_whens(content)`, for each condition on `fate` in a visit's or scene's `when`: `unknown_id` at `<where>.fate`
for a patron with no fate on Everyone else is all right's row, `unknown_state` at `<where>.is[j]` for a state not in
`engine.FATE_STATES`, and for a visit `unsettled_state` there, since a fate can still come to be met."""

from collections.abc import Iterator

from ...engine import Content, EndingType
from ...engine.endings.fixed import FATE_STATES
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


def check_fate_whens(content: Content) -> Iterator[Problem]:
    endings = content.endings
    row = None if endings is None else endings.of_kind("everyone_else")
    patrons = {f.patron for f in (() if row is None else row.fates)}
    gated = [(f"visits[{i}].when", v.when, True) for i, v in enumerate(content.visits)]
    gated += [(f"scenes[{i}].when", s.when, False) for i, s in enumerate(content.scenes)]
    for where, when, is_visit in gated:
        found = () if when is None else when.conditions
        for k, c in enumerate(found):
            if c.fate is None:
                continue
            at = where if len(found) == 1 else f"{where}[{k}]"
            if c.fate not in patrons:
                yield Problem(f"{at}.fate", "unknown_id")
            for j, x in enumerate(c.states):
                if x not in FATE_STATES:
                    yield Problem(f"{at}.is[{j}]", "unknown_state")
                elif is_visit:
                    yield Problem(f"{at}.is[{j}]", "unsettled_state")
