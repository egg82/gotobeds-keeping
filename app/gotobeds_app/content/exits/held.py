"""Whether a settling visit can end `left`: it does when the shop holds none of its `wants` as it goes
(`engine/counter/visits.py`, `settle_trade`), so it cannot only when one of them is sure to be in stock when it comes.

`sure(world, v)`: a counter remedy among `v`'s wants that the shop starts with (`on_hand`) and that nothing can take
before `v`'s placed slot (a visit is placed once, `placed_twice`). What takes a counter remedy: a reply that hands it
over (any slot), another trade visit that wants it (its placed slots; any slot for one the pool can draw), and a
sourcing that wants it (a forager any slot, the herb bed any afternoon, a cart lot the afternoon of the first day it is on
the cart). A visit the pool can draw, or placed on no played day, has no sure want."""

from ...engine import Slot, Visit, World
from ...engine.counter.customers import is_customer
from ...engine.day import ORDER
from ...engine.supply.lots import on_cart

When = tuple[int, int]
"""(day, index of the slot in `ORDER`)."""

FIRST: When = (1, 0)


def _placed(world: World, beat: str) -> tuple[When, ...]:
    return tuple((d.day, ORDER.index(s)) for d in world.content.days.played for s, bs in d.beats.items() if beat in bs)


def _first_cart(world: World, sourcing: str, event: str) -> When | None:
    last = max((d.day for d in world.content.days.played), default=0)
    return next(((d, ORDER.index(Slot.AFTERNOON)) for d in range(1, last + 1) if sourcing in on_cart(world, event, d)), None)


def _takes(world: World, remedy: str, visit: str) -> list[When | None]:
    """When each thing but `visit` that can take `remedy` first can; None for one that never comes."""
    content = world.content
    out: list[When | None] = []
    if any(r.hands_over == remedy for v in content.visits for r in v.on_outcome.values()):
        out.append(FIRST)
    for v in content.visits:
        if v.id != visit and v.kind == "trade" and remedy in v.wants:
            placed = _placed(world, v.id)
            out.append(FIRST if is_customer(world, v.id) else min(placed, default=None))
    for s in content.sourcing:
        if remedy not in s.wants:
            continue
        if s.supply.kind == "forage":
            out.append(FIRST)
        elif s.supply.kind == "herb_bed":
            out.append((1, ORDER.index(Slot.AFTERNOON)))
        else:
            out.append(_first_cart(world, s.id, s.supply.ref or ""))
    return out


def sure(world: World, v: Visit) -> str | None:
    placed = _placed(world, v.id)
    if not placed or is_customer(world, v.id):
        return None
    stocked = {r.id: r.on_hand for r in world.content.remedies}
    return next((w for w in v.wants if stocked.get(w, 0) > 0
                 and all(t is None or max(placed) < t for t in _takes(world, w, v.id))), None)
