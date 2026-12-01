"""`back_room_contract`'s world plus two scenes on day 1's afternoon, each keyed on the patron `pat`'s trust band:
`s_close` comes only while it is `"close"`, `s_low` only while it is `"wary"`. A test sets the starting trust with
`with_trust`, since one visit alone cannot carry a patron to a bond."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import Next, State, World, content_from_data, counter
from tests.back_room_contract.build import Case, Keeping, content_data
from tests.visits_contract.build import calendar, do, place


def data() -> dict[str, Any]:
    d = content_data()
    d["scenes"] = [
        {"id": "s_close", "cast": ["pat"], "lines": ["l"], "trust": {"patron": "pat", "is": ["close"]}, "source": "draft"},
        {"id": "s_low", "cast": ["pat"], "lines": ["l"], "trust": {"patron": "pat", "is": ["wary"]}, "source": "draft"},
    ]
    d["days"]["played"][0]["afternoon"] = ["s_close", "s_low"]
    return d


def world(d: dict[str, Any] | None = None) -> World:
    return World(calendar(), content_from_data(d if d is not None else data()), {"case": Case()}, {"k": Keeping()})


def with_trust(state: State, value: int) -> State:
    return replace(state, trust=(("pat", value),))


def afternoon_beats(w: World, value: int) -> list[str]:
    """The beats that come to the counter on day 1's afternoon with `pat`'s trust at `value`, in order."""
    state = with_trust(place(w, 1, "afternoon"), value)
    out: list[str] = []
    while (beat := counter(state, w)) is not None:
        out.append(beat)
        state = do(state, w, Next())
    return out
