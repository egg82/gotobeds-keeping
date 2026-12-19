"""The kinds of condition the branch checker steers, and where a condition on a beat, the marsh's hold or a patron's fate
stands while a run is judged (`check.py`)."""

from collections.abc import Callable

from gotobeds_app.engine import State, When, World, hold_band, standing
from gotobeds_app.engine.content.kinds.when_data import CONDITION_KEYS
from gotobeds_app.engine.endings.fixed import fate_holds
from gotobeds_app.engine.passing.stood import stands
from gotobeds_app.engine.standing.lapsed import lapse_holds
from gotobeds_app.engine.standing.rival_trade import rival_trade

KIND = {"beat": "branch", "trust": "trust", "asked": "asked", "terms": "terms", "hold": "hold", "fate": "fate", "lapsed": "lapsed", "rival_trade": "rival_trade"}
WANTED = {"trust": "{}'s trust", "asked": "{}'s asking", "terms": "{}'s last terms"}


def condition_kind(c: When) -> str:
    """Which steering condition `c` takes: "terms", "trust", "asked", "hold", "fate", "lapsed", "rival_trade", "beat", or "placed" for one the
    day fixes (season, weather, calendar). Any other kind is a `ValueError` naming it."""
    if placed(c):
        return "placed"
    if c.terms is not None:
        return "terms"
    if c.fate is not None:
        return "fate"
    if c.lapsed is not None:
        return "lapsed"
    if c.rival_trade is not None:
        return "rival_trade"
    return "trust" if c.trust is not None else "asked" if c.asked is not None else "hold" if c.hold else beat_kind(c)


def placed(c: When) -> bool:
    return c.season is not None or c.weather is not None or c.calendar is not None


def beat_kind(c: When) -> str:
    if c.beat is None:
        raise ValueError(f"the branch checker has no steering for a condition on {next(k for k in CONDITION_KEYS if getattr(c, k) is not None)}")
    return "beat"


def raw(world: World, c: When, state: str) -> str:
    """The state to steer `c`'s beat into for it to stand `state`: a diagnosis stands `left` only as its second chance
    left stands in for it, so it is let go itself."""
    first = next((v for v in world.content.visits if v.id == c.beat), None)
    return "none" if state == "left" and first is not None and first.kind == "diagnosis" else state


def anchor(world: World, c: When, state: str) -> Callable[[State], str]:
    """Where condition `c`, on a beat, the marsh's hold, a patron's fate, a promise lapsed or a trade's rivals, stands in a state."""
    if c.hold is not None:
        reading = c.hold
        return lambda s: hold_band(s, world, reading)
    if c.fate is not None:
        patron = c.fate
        return lambda s: state if fate_holds(s, world, patron, (state,)) else ""
    if c.lapsed is not None:
        visits = c.lapsed
        return lambda s: state if lapse_holds(s, world, visits, (state,)) else ""
    if c.rival_trade is not None:
        trade = c.rival_trade
        return lambda s: rival_trade(s, world, trade)
    on = c.beat or ""
    if raw(world, c, state) != state:
        return lambda s: stands(s, world, on)
    return lambda s: standing(s, on)


def wanted(c: When) -> str:
    if c.fate is not None:
        return f"{c.fate}'s fate"
    if c.lapsed is not None:
        return f"the promise of {', '.join(c.lapsed)} lapsed as"
    if c.rival_trade is not None:
        return f"the trades that want what {c.rival_trade} wants"
    return f"the marsh's {c.hold}" if c.hold is not None else "its when beat standing"
