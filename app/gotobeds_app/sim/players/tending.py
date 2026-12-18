"""A keeper with the weekly habit (`policies/load.py`, `tends`): on the first afternoon of a week whose herb bed is not yet
tended, while `Source` would take it, it tends the bed before anything else (`engine/supply/bed.py`). Otherwise it plays
as `player` does. It keys on the bed's own refusal, never on a day number."""

import functools
import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Refused, Slot, Source, State, World
from gotobeds_app.engine.supply.bed import tended

from . import Player
from .applied import applied


def _takes(state: State, world: World, command: Source) -> bool:
    try:
        applied(state, command, world)
    except Refused:
        return False
    return True


def tending_weekly(player: Player) -> Player:
    """`player`, tending the herb bed once a week as soon as it can."""

    @functools.wraps(player)
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if state.slot is Slot.AFTERNOON:
            for s in world.content.sourcing:
                if s.supply.kind == "herb_bed" and not tended(world, s, state.bought, state.day) and _takes(state, world, Source(s.id)):
                    return Source(s.id)
        return player(state, library, world, rng)
    return chooser
