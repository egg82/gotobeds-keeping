"""The checks on a `when` on `lapsed` (`engine/standing/lapsed.py`): `unknown_id` at `<where>.lapsed[k]` for a visit
content does not have, `unknown_state` at `<where>.is[j]` for a state that is neither `"never"` nor the outcome of a
reply of one of those visits that owes work, and for a visit `unsettled_state` for each (a promise can still lapse)."""

from collections.abc import Iterator

from ...engine import Content, When
from ...engine.standing.lapsed import NEVER
from ..problem import Problem


def lapsed_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    owing = {NEVER}
    for k, visit in enumerate(when.lapsed or ()):
        found = content.visit_by_id.get(visit)
        if found is None:
            yield Problem(f"{where}.lapsed[{k}]", "unknown_id")
            continue
        owing |= {o for o, r in found.on_outcome.items() if r.owes_work}
    for j, x in enumerate(when.states):
        if x not in owing:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
