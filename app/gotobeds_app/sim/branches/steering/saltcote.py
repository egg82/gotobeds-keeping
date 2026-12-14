"""Steering a `when` on the hold's `saltcote` reading (`engine/marsh/hold.py`): the count is the content's base plus each
listed child whose `stands` holds, so a run is aimed at every child's `stands` beat: its first state for the band that
counts the child (`"forty_one"`), a turned-down reply for the band that does not (`"forty"`). `"none"` (before the count
day) has no aims of its own."""

from gotobeds_app.engine import World

GONE = "declined"
"""The state a child's `stands` beat is aimed at when the child is not to stand."""


def saltcote_states(world: World, band: str) -> tuple[tuple[str, str], ...]:
    """`(beat, state)` for each child's `stands` beat that puts the count in `band`."""
    law = world.content.saltcote
    if law is None or band == "none":
        return ()
    return tuple((c.beat, c.states[0] if band == "forty_one" else GONE) for child in law.children for c in child.stands.conditions
                 if c.beat is not None)
