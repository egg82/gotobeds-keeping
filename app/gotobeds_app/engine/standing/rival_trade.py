"""Whether another trade already took what a trade visit wants (docs/decisions/workings.md, "A calling back is a sealed
bottle"). The shop's one `reed_salve` has no recipe and three trades want it, so once one is made the others have
nothing to ask for. The trade named is never counted itself, so making it does not bring the beat that stands in for
it."""

from ..content import Content, Visit
from ..passing.stood import standing
from ..state import State
from ..world import World

RIVAL_TRADE_STATES = ("traded", "untraded")
"""Where a `when` on `rival_trade` stands: another trade that wants what the one named wants was made, or none was."""


def rival_trades(content: Content, trade: str) -> tuple[Visit, ...]:
    """Each other trade visit that shares a want with the trade visit `trade`; none when `trade` is no trade visit."""
    named = content.visit_by_id.get(trade)
    if named is None or named.kind != "trade":
        return ()
    return tuple(v for v in content.visits if v.kind == "trade" and v.id != trade and set(v.wants) & set(named.wants))


def rival_trade(state: State, world: World, trade: str) -> str:
    return "traded" if any(standing(state, v.id) == "traded" for v in rival_trades(world.content, trade)) else "untraded"
