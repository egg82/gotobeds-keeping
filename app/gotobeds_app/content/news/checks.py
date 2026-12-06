"""A `when` on `said` names a news line that exists and that a visit can write into `State.said`: a candidate that has a
`when` of its own (`counter/news.py`), since no other line is recorded and a condition on one could never hold."""

from collections.abc import Iterator

from ...engine import SAID_STATES, Content, When
from ..problem import Problem


def said_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """`unknown_id` at `<where>.said` for a line content does not have, `never_said` for one no candidate with a `when`
    carries, and `unknown_state` at `<where>.is[j]` for a state that is not in `SAID_STATES`, and, on a visit's own `when`, `unsettled_state`: a
    line can still be said, so a visit may not wait on it, as on the hold."""
    if all(x.id != when.said for x in content.lines):
        yield Problem(f"{where}.said", "unknown_id")
    elif all(n.line != when.said or n.when is None for v in content.visits for n in v.news):
        yield Problem(f"{where}.said", "never_said")
    for j, x in enumerate(when.states):
        if x not in SAID_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
