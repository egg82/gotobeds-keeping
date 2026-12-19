"""Parsers for a `when`: one condition or a list of them that must all hold."""

from dataclasses import replace
from typing import Any

from ...fields import Fault, at, count, listed, obj, text, texts
from ..model import When

CONDITION_KEYS = ("beat", "trust", "hold", "asked", "terms", "ending", "door", "fiction", "way", "ring", "heavier", "fate", "returned", "slept", "clue", "said", "years", "season", "weather", "calendar", "first_case", "made", "lapsed", "pool", "record", "rival_trade")
"""The kinds of condition: each names the `When` field it fills, bar `beat`, whose value is the first positional field.
A new kind is a name here and a field on `When` after the last."""
DEFAULT_STATES = {"said": ("said",), "calendar": ("in",)}
"""The kinds whose `is` may be left out, and the state each then names."""
SPAN = 400
"""The most days a `calendar` window reaches before or after the start (`Calendar.SEARCH_DAYS`)."""


def _condition(data: Any, here: str) -> When:
    w = obj(data, here, (), ("is", "within", "job", "ailment", *CONDITION_KEYS))
    named = [k for k in CONDITION_KEYS if k in w]
    if len(named) != 1:
        raise Fault(here, "conflicting_fields")
    kind = named[0]
    if "job" in w and kind != "terms":
        raise Fault(at(here, "job"), "conflicting_fields")
    if "ailment" in w and kind != "pool":
        raise Fault(at(here, "ailment"), "conflicting_fields")
    if "is" not in w and kind not in DEFAULT_STATES:
        raise Fault(at(here, "is"), "missing_field")
    if ("within" in w) != (kind == "calendar"):
        raise Fault(at(here, "within"), "missing_field" if kind == "calendar" else "conflicting_fields")
    states = texts(w["is"], at(here, "is"), 1) if "is" in w else DEFAULT_STATES[kind]
    if kind == "calendar":
        span = listed(w["within"], at(here, "within"))
        if len(span) != 2:
            raise Fault(at(here, "within"), "bad_value")
        first, last = (count(x, at(here, f"within[{i}]"), -SPAN, SPAN) for i, x in enumerate(span))
        if first > last:
            raise Fault(at(here, "within"), "bad_value")
        return When(None, states, calendar=text(w[kind], at(here, kind)), within=(first, last))
    if kind == "heavier":
        return When(None, states, heavier=texts(w["heavier"], at(here, "heavier")))
    if kind == "lapsed":
        return When(None, states, lapsed=texts(w["lapsed"], at(here, "lapsed"), 1))
    on = text(w[kind], at(here, kind))
    filled: dict[str, Any] = {kind: on, **{k: text(w[k], at(here, k)) for k in ("job", "ailment") if k in w}}
    return When(on, states) if kind == "beat" else When(None, states, **filled)


def when_from_data(data: Any, here: str) -> When:
    """A `when`: one condition (a beat's state, a patron's trust band, a band of the marsh's hold, a villager's asking,
    a patron's last terms, the ending's colouring, the patron at its door, the colouring of whichever ending carries a
    fiction, how far a patron's way has come, where a ring stands, which of a pair of costs was paid more often, which
    list entry met a patron's fate, whether a news line was said, or which promise of a visit lapsed), or a list of them that
    must all hold."""
    if not isinstance(data, list):
        return _condition(data, here)
    first, *rest = (_condition(c, f"{here}[{i}]") for i, c in enumerate(listed(data, here, 1)))
    return replace(first, also=tuple(rest))
