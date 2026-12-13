"""Holding a visit or scene out by its own `when`: a run steered to it `unmet` lets go the beat it waits on, in a state its
`when` does not name, so it never comes on its day (#1095, #1096). That beat's second chance, when placed after the held
beat's day, is taken at its best, so a later beat waiting on the first offer's named states still comes."""

from gotobeds_app.engine import World, when_of

from ..placed import LET_GO, placed_days
from ..steer import Aim
from ..trust import best


def held_out(world: World, beat: str) -> tuple[Aim, ...]:
    """Aims that keep `beat` from coming on its day: the first visit its `when` waits on whose let-go state that `when`
    does not name, let go, and that visit's later second chances taken. Empty when `beat` is no placed visit or scene
    with such a condition."""
    when, day = when_of(world, beat), placed_days(world)
    on = day.get(beat)
    if when is None or on is None:
        return ()
    for c in when.conditions:
        first = world.content.visit_by_id.get(c.beat or "")
        if first is None or first.kind not in LET_GO or LET_GO[first.kind] in c.states:
            continue
        again = tuple((v.id, best(v)) for v in world.content.visits
                      if v.second_chance_of == first.id and day.get(v.id, 0) > on)
        return ((first.id, LET_GO[first.kind]), *again)
    return ()


def held_apart(world: World, beat: str, other: str) -> tuple[Aim, ...]:
    """`other` held out by its own `when` (`held_out`) for a run steered to `beat`. Empty when that lets go a visit a
    condition of `beat` names in other states only: the run aims that visit at a named state instead."""
    when, held = when_of(world, beat), held_out(world, other)
    clash = held and when is not None and any(o.beat == held[0][0] and held[0][1] not in o.states for o in when.conditions)
    return () if clash else held

