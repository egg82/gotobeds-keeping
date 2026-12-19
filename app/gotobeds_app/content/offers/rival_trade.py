"""The checks on a `when` on `rival_trade` (`engine/standing/rival_trade.py`), for a visit or scene alike:

- `unknown_id` at `<where>.rival_trade` for no trade visit; `not_scarce` there unless the trade wants one remedy, the shop
  starts with one of it and no recipe makes it, so another trade made always leaves none.
- `unknown_state` at `<where>.is[j]` for a state not in `RIVAL_TRADE_STATES`.
- `when_too_soon` at `<where>` for a beat the calendar lists placed no more than `CERTAIN_DAYS` after a rival trade: the
  calendar could show it coming and be wrong."""

from collections.abc import Iterator, Mapping

from ...engine import CERTAIN_DAYS, Content, When
from ...engine.standing.rival_trade import RIVAL_TRADE_STATES, rival_trades
from ..problem import Problem


def rival_trade_when(content: Content, where: str, when: When, beat: str, listed: bool, days: Mapping[str, int]) -> Iterator[Problem]:
    """Nothing for a `when` on any other kind. `listed`: the calendar shows `beat` coming; `days`: each placed beat's day."""
    if when.rival_trade is None:
        return
    trade = content.visit_by_id.get(when.rival_trade)
    if trade is None or trade.kind != "trade":
        yield Problem(f"{where}.rival_trade", "unknown_id")
        return
    held = {r.id: r.on_hand for r in content.remedies}
    if len(trade.wants) != 1 or held.get(trade.wants[0]) != 1 or any(r.makes == trade.wants[0] for r in content.recipes):
        yield Problem(f"{where}.rival_trade", "not_scarce")
    yield from (Problem(f"{where}.is[{j}]", "unknown_state") for j, x in enumerate(when.states) if x not in RIVAL_TRADE_STATES)
    if listed and beat in days and any(days[beat] <= days[v.id] + CERTAIN_DAYS for v in rival_trades(content, trade.id) if v.id in days):
        yield Problem(where, "when_too_soon")
