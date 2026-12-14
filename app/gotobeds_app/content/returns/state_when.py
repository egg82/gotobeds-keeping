"""The checks on a `when` that reads the save as the day goes: whether a return scene was shown today
(`State.returned`), whether this day's morning, or any so far, is slept through (`State.slept`), whether any recipe, or one named, has been made
(`State.made`) and whether a shelf's clue has been seen (`State.clues`), and, in `years_when.py`, whether the years spent have reached a band, and in `record_when.py`, the counter's record. A visit may wait on none of them, since the calendar could not show it coming."""

from collections.abc import Collection, Iterator

from ...engine import CLUE_STATES, MADE_STATES, RETURNED_STATES, SLEPT_STATES, When
from ..problem import Problem
from .record_when import record_when
from .years_when import years_when


def _states(where: str, when: When, known: tuple[str, ...], is_visit: bool) -> Iterator[Problem]:
    for j, x in enumerate(when.states):
        if x not in known:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def _returned(where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    if when.returned is None:
        return
    if when.returned != "today":
        yield Problem(f"{where}.returned", "bad_value")
    yield from _states(where, when, RETURNED_STATES, is_visit)


def state_when(where: str, when: When, is_visit: bool, shelves: Collection[str], recipes: Collection[str]) -> Iterator[Problem]:
    """The problems of `when`'s condition on `returned`, `slept`, `made`, `clue`, `years` or `record`; nothing for any other."""
    yield from _returned(where, when, is_visit)
    yield from years_when(where, when, is_visit)
    yield from record_when(where, when, is_visit)
    if when.slept is not None:
        if when.slept not in ("today", "ever"):
            yield Problem(f"{where}.slept", "bad_value")
        yield from _states(where, when, SLEPT_STATES, is_visit)
    if when.made is not None:
        if when.made != "any" and when.made not in recipes:
            yield Problem(f"{where}.made", "unknown_id")
        yield from _states(where, when, MADE_STATES, is_visit)
    if when.clue is not None:
        if when.clue not in shelves:
            yield Problem(f"{where}.clue", "unknown_id")
        yield from _states(where, when, CLUE_STATES, is_visit)
