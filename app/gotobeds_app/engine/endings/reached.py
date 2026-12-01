"""The ending reached, as a value `State.ending` can hold once it is fixed (`pick.py`)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reached:
    id: str
    kind: str
    colouring: str
    door: str | None = None
    """The second patron, at the door in the last scene of a single patron's ending; None for any other."""
    started: tuple[str, ...] = ()
    """The patrons with a piece of their way written, in content order: Spread thin's last week visits each."""
