"""The Saltcote count (docs/decisions/marsh.md, "Cobb counts the Saltcote children"; story bible, Story tab, "Saltcote,
in every game"): the children kept in the Saltcote shallows, counted by Cobb on the content's count day. Derived from
the save, never stored: the content's `base` plus each listed child whose `stands` holds now. The API serves it from the
count day on, the page draws it, the simulator checks it against the children seen walking home, and the endings read
it and each child by id."""

from ..passing.beat_state import holds
from ..state import State
from ..world import World


def children_standing(state: State, world: World) -> tuple[str, ...]:
    """The listed children who stand in the shallows now, in content order."""
    law = world.content.saltcote
    return () if law is None else tuple(c.id for c in law.children if holds(state, world, c.stands))


def saltcote_count(state: State, world: World) -> int | None:
    """How many Saltcote children stand now; None when the content counts none."""
    law = world.content.saltcote
    return None if law is None else law.base + len(children_standing(state, world))


def saltcote_counted(state: State, world: World) -> int | None:
    """The count once Cobb has taken it (from the count day's morning: he comes at ten); None before, or when the
    content counts none."""
    law = world.content.saltcote
    return None if law is None or state.day < law.day else saltcote_count(state, world)
