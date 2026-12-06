"""Parsers for a `when`: one condition or a list of them that must all hold."""

from typing import Any

from ...fields import Fault, at, listed, obj, text, texts
from ..model import When

_ON = ("beat", "trust", "hold", "asked", "terms", "ending", "door", "fiction", "way", "ring", "heavier", "fate", "returned")


def _condition(data: Any, here: str) -> When:
    w = obj(data, here, ("is",), _ON)
    named = [k for k in _ON if k in w]
    if len(named) != 1:
        raise Fault(here, "conflicting_fields")
    states = texts(w["is"], at(here, "is"), 1)
    if named[0] == "heavier":
        return When(None, states, heavier=texts(w["heavier"], at(here, "heavier")))
    on = text(w[named[0]], at(here, named[0]))
    if named[0] == "beat":
        return When(on, states)
    if named[0] == "trust":
        return When(None, states, trust=on)
    if named[0] == "terms":
        return When(None, states, terms=on)
    if named[0] == "ending":
        return When(None, states, ending=on)
    if named[0] == "door":
        return When(None, states, door=on)
    if named[0] == "fiction":
        return When(None, states, fiction=on)
    if named[0] == "way":
        return When(None, states, way=on)
    if named[0] == "ring":
        return When(None, states, ring=on)
    if named[0] == "fate":
        return When(None, states, fate=on)
    if named[0] == "returned":
        return When(None, states, returned=on)
    return When(None, states, hold=on) if named[0] == "hold" else When(None, states, asked=on)


def when_from_data(data: Any, here: str) -> When:
    """A `when`: one condition (a beat's state, a patron's trust band, a band of the marsh's hold, a villager's asking,
    a patron's last terms, the ending's colouring, the patron at its door, the colouring of whichever ending carries a
    fiction, how far a patron's way has come, where a ring stands, which of a pair of costs was paid more often, or
    which list entry met a patron's fate), or a list of them that must all hold."""
    if not isinstance(data, list):
        return _condition(data, here)
    first, *rest = (_condition(c, f"{here}[{i}]") for i, c in enumerate(listed(data, here, 1)))
    return When(first.beat, first.states, first.trust, first.hold, first.asked, first.terms, tuple(rest), first.ending,
                first.door, first.fiction, first.way, first.ring, first.heavier, first.fate, first.returned)
