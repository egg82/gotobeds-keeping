"""The record of once-limited lines that were shown (`State.said`): a line limited to once a save, such as a news line
(`news.py`), is written when it is rendered, and the rest of the game reads it as `was_said`. A line that
may repeat is never written, except a bag vignette, written so the year's bag can pass over it (`idle.py`). A closer or a
scene with its own once-limited lines calls `note_said` where it shows one."""

from ..passing.kept import Kept
from ..state import State, replace


def was_said(state: State, line: str) -> bool:
    """`line` was shown by anything that writes the record."""
    return line in _lines(state.said)


_lines_kept = Kept[None, frozenset[str]]()


def _lines(said: tuple[tuple[str, str, int], ...]) -> frozenset[str]:
    """The lines on `said`, worked out once per record (`passing/kept.py`): a state that writes no line keeps the record
    it came from."""
    kept = _lines_kept.of(said)
    found = kept.get(None)
    if found is None:
        found = frozenset(line for _, line, _ in said)
        kept[None] = found
    return found


def said_at(state: State, where: str) -> str | None:
    """The line `where` (a visit id) showed, or None when it showed none that was written."""
    return next((line for at, line, _ in state.said if at == where), None)


def said_on(state: State, day: int) -> tuple[str, ...]:
    """The lines written as shown on `day`."""
    return tuple(line for _, line, on in state.said if on == day)


def note_said(state: State, where: str, line: str) -> State:
    """`state` with `line`, shown by `where` today, written down; unchanged when `where` already has one written."""
    return state if said_at(state, where) is not None else replace(state, said=(*state.said, (where, line, state.day)))


def said_in_stay(state: State, where: str) -> str | None:
    """The line `where` (a visit id) showed on today's stay, or None; an earlier stay's line is not today's."""
    return next((line for at, line, on in state.said if at == where and on == state.day), None)


def note_said_in_stay(state: State, where: str, line: str) -> State:
    """`state` with `line` written for `where`'s stay today; unchanged when the stay already has one written."""
    return state if said_in_stay(state, where) is not None else replace(state, said=(*state.said, (where, line, state.day)))
