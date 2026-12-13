"""The check on a `when` on `record` (`engine/standing/record.py`): the value is a key of `RECORDS`, each state one it
stands in, and a visit may not wait on one (the record moves with every serve and lapse)."""

from collections.abc import Iterator

from ...engine import When
from ...engine.standing.record import RECORDS
from ..problem import Problem


def record_when(where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """`unknown_id` at `<where>.record` for a value not in `RECORDS`, `unknown_state` at `<where>.is[j]` for a state that
    reading does not stand in, and, on a visit's own `when`, `unsettled_state`. Nothing for a `when` on any other kind."""
    if when.record is None:
        return
    states = RECORDS.get(when.record)
    if states is None:
        yield Problem(f"{where}.record", "unknown_id")
        return
    for j, x in enumerate(when.states):
        if x not in states:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
