"""The street seeing the years spent (docs/decisions/workings.md, "The street sees the years spent"): a line keyed on a
band of the years spent (`years_band`) plays once a save, and at most one such line comes on a played day, whichever way
it comes (a news candidate, a closing). Both limits live in `State.said`: the line itself is written once shown, and so
is a marker under the day's key, which `note_said` refuses to write twice."""

from ..counter.said import note_said, said_at
from ..content import When
from ..state import State
from .costs import years_band


def _today(state: State) -> str:
    return f"day:{state.day}"


def reading(state: State) -> str:
    """The band a `when` on `years` reads: the years' band, or `"none"` once a line keyed on it has come today."""
    return "none" if said_at(state, _today(state)) is not None else years_band(state)


def keyed(when: When | None) -> bool:
    """`when` has a condition on `years`: the line it gates is one the street says of the years spent."""
    return when is not None and any(c.years is not None for c in when.conditions)


def note_shown(state: State, line: str) -> State:
    """`state` with `line`, a line keyed on `years`, written down as today's."""
    return note_said(state, _today(state), line)
