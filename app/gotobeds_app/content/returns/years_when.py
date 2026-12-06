"""The check on a `when` on `years`: the value is `"spent"`, the states are `YEARS_BANDS` names, and a visit may not wait
on one (it moves with the night's work, as on the hold)."""

from collections.abc import Iterator

from ...engine import YEARS_BANDS, When
from ..problem import Problem


def years_when(where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """`bad_value` at `<where>.years` for a value but `"spent"`, `unknown_state` at `<where>.is[j]` for a state that is not
    a band, and, on a visit's own `when`, `unsettled_state`. Nothing for a `when` on any other kind."""
    if when.years is None:
        return
    if when.years != "spent":
        yield Problem(f"{where}.years", "bad_value")
    bands = tuple(band for band, _ in YEARS_BANDS)
    for j, x in enumerate(when.states):
        if x not in bands:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")

