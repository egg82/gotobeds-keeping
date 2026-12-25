"""The states a pool entry's `when` waits on (`checks.py` checks its beats): `unknown_state` at
`customers.pool[i].when.is[j]` (`when[k].is[j]` in a list) for a state its beat can never stand in, as for a visit's own
`when`. Such an entry would never be drawn on that state, and nothing in play would say so."""

from collections.abc import Iterator, Mapping

from ...engine import Content
from ...minigames import forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading
from ..when_checks import beat_states, conditions


def check_pool_states(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                      callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    for i, c in enumerate(content.customers.pool if content.customers is not None else ()):
        for at, k in conditions(c.when, f"customers.pool[{i}].when"):
            if k.beat in content.visit_by_id or k.beat in content.scene_by_id:
                can = beat_states(content, threadings, unthreadings, k.beat, callings, forgettings)
                yield from (Problem(f"{at}.is[{j}]", "unknown_state") for j, x in enumerate(k.states) if x not in can)
