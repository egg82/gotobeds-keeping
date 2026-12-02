"""The checks on an ending's `fates` (`engine/content/model_endings.py`), which `check_endings` runs per ending:
`unknown_id` at `<where>.fates[i].patron` for no villager and `not_patron` there for one who is not a patron;
`duplicate_id` at `<where>.fates[i]` for a patron with a second fate; and, at `.not_by[j]`, `unknown_id` for no grimoire
entry and `not_patrons_entry` for an entry that is not about that patron's line on Ebba's list. That every patron's fate
is met by some entry is a test on the shipped content (`tests/ending_contract/test_all_right.py`), and that each has two
routes is the route floor's.

`check_fate_whens(content)`, for each condition on `fate` in a visit's or scene's `when`: `unknown_id` at `<where>.fate`
for a patron with no fate on Everyone else is all right's row, `unknown_state` at `<where>.is[j]` for a state that is
neither `UNMET` nor an entry that meets that fate (`engine/endings/fixed.py`, `meeting`), and for a visit
`unsettled_state` at `UNMET`, since a fate can still come to be met; a named entry, once written, stays written."""

from collections.abc import Iterator

from ...engine import Content, EndingType
from ...engine.endings.fixed import UNMET, meeting
from ..problem import Problem


def check_fates(content: Content, e: EndingType, where: str) -> Iterator[Problem]:
    roles = {v.id: v.role for v in content.villagers}
    about = {x.id: x.about for x in content.grimoire.entries}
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
        for j, entry in enumerate(fate.not_by):
            if entry not in about:
                yield Problem(f"{at}.not_by[{j}]", "unknown_id")
            elif about[entry] != ("list", fate.patron):
                yield Problem(f"{at}.not_by[{j}]", "not_patrons_entry")


def check_fate_whens(content: Content) -> Iterator[Problem]:
    endings = content.endings
    row = None if endings is None else endings.of_kind("everyone_else")
    states = {f.patron: {UNMET, *(x.id for x in meeting(content, f))} for f in (() if row is None else row.fates)}
    gated = [(f"visits[{i}].when", v.when, True) for i, v in enumerate(content.visits)]
    gated += [(f"scenes[{i}].when", s.when, False) for i, s in enumerate(content.scenes)]
    for where, when, is_visit in gated:
        found = () if when is None else when.conditions
        for k, c in enumerate(found):
            if c.fate is None:
                continue
            at = where if len(found) == 1 else f"{where}[{k}]"
            if c.fate not in states:
                yield Problem(f"{at}.fate", "unknown_id")
            for j, x in enumerate(c.states):
                if x not in states.get(c.fate, {UNMET}):
                    yield Problem(f"{at}.is[{j}]", "unknown_state")
                elif is_visit and x == UNMET:
                    yield Problem(f"{at}.is[{j}]", "unsettled_state")
