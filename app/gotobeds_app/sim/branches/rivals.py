"""A trade aimed `traded` spends what it wants, and a remedy the shop holds too few of for every trade that wants it goes to
the first trade played: the trades beside it that want the same remedy are aimed `left`, so the one aimed is not refused
`not_in_stock` (the single `reed_salve` is wanted by three trades, so each is reached in a run of its own)."""

from gotobeds_app.engine import World

from .steer import Aim


def rivals(world: World, beat: str) -> tuple[Aim, ...]:
    """Each other trade that wants a remedy `beat`, a trade, wants and the shop holds fewer of than there are trades
    wanting it, aimed `left`."""
    content = world.content
    trade = content.visit_by_id.get(beat)
    if trade is None or trade.kind != "trade":
        return ()
    scarce = {r.id for r in content.remedies if r.id in trade.wants and r.on_hand < sum(
        r.id in v.wants for v in content.visits if v.kind == "trade")}
    return tuple((v.id, "left") for v in content.visits
                 if v.kind == "trade" and v.id != beat and scarce & set(v.wants))
