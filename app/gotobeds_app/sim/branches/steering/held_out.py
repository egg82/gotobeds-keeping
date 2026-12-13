"""Holding a visit out by its own `when`: a run steered to a visit `unmet` lets go the beat that visit waits on, in a state
its `when` does not name, so the visit never comes on its day (#1095, #1096). That beat's second chance, when placed after
the held visit's day, is taken at its best, so a later beat waiting on the first offer's named states still comes."""

from gotobeds_app.engine import World

from ..placed import LET_GO, placed_days
from ..steer import Aim
from ..trust import best


def held_out(world: World, visit: str) -> tuple[Aim, ...]:
    """Aims that keep `visit` from coming on its day: the first beat its `when` waits on whose let-go state that `when`
    does not name, let go, and that beat's later second chances taken. Empty when `visit` is no placed visit with such a
    condition."""
    found, day = world.content.visit_by_id.get(visit), placed_days(world)
    on = day.get(visit)
    if found is None or found.when is None or on is None:
        return ()
    for c in found.when.conditions:
        first = world.content.visit_by_id.get(c.beat or "")
        if first is None or first.kind not in LET_GO or LET_GO[first.kind] in c.states:
            continue
        again = tuple((v.id, best(v)) for v in world.content.visits
                      if v.second_chance_of == first.id and day.get(v.id, 0) > on)
        return ((first.id, LET_GO[first.kind]), *again)
    return ()
