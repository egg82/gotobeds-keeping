"""The record of once-limited lines that were shown (`State.said`): a line limited to once a save, such as a news candidate
with a `when` (`news.py`), is written when it is rendered, and the rest of the game reads it as `was_said`. A line that
may repeat is never written. A closer or a scene with its own once-limited lines calls `note_said` where it shows one."""

from dataclasses import replace

from ..state import State


def was_said(state: State, line: str) -> bool:
    """`line` was shown by anything that writes the record."""
    return any(said == line for _, said, _ in state.said)


def said_at(state: State, where: str) -> str | None:
    """The line `where` (a visit id) showed, or None when it showed none that was written."""
    return next((line for at, line, _ in state.said if at == where), None)


def said_on(state: State, day: int) -> tuple[str, ...]:
    """The lines written as shown on `day`."""
    return tuple(line for _, line, on in state.said if on == day)


def note_said(state: State, where: str, line: str) -> State:
    """`state` with `line`, shown by `where` today, written down; unchanged when `where` already has one written."""
    return state if said_at(state, where) is not None else replace(state, said=(*state.said, (where, line, state.day)))
