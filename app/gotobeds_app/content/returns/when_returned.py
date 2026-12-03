"""The check on a `when` on whether a return scene was shown today (`State.returned`)."""

from collections.abc import Iterator

from ...engine import RETURNED_STATES, When
from ..problem import Problem


def returned_when(where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on whether a return scene was shown today; nothing for any other. It is read only as the day goes, so a
    visit may not wait on it."""
    if when.returned is None:
        return
    if when.returned != "today":
        yield Problem(f"{where}.returned", "bad_value")
    for j, x in enumerate(when.states):
        if x not in RETURNED_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
