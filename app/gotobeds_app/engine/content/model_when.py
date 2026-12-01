"""A beat's `when`, as a frozen value: what a visit or scene waits on, and what writes a grimoire entry."""

from dataclasses import dataclass


@dataclass(frozen=True)
class When:
    """A beat comes only while beat `beat` stands in one of `states`: `"open"` (on the ledger, undiagnosed), `"owed"`
    (on the ledger, owed work), `"unmet"` (neither on the ledger nor concluded), or the last result it recorded (an
    outcome id, `"traded"`, `"left"`, `"seen"`, `"none"`). With `trust` set instead, `beat` is None and `states` are
    bands: the beat comes only while that patron's trust stands in one of them (`standing/patrons.py`, `BANDS`)."""
    beat: str | None
    states: tuple[str, ...]
    trust: str | None = None
    """The patron whose trust band `states` names, or None for a `when` on a beat."""
