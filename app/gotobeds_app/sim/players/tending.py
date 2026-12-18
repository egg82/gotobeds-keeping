"""A keeper with the weekly habit (`policies/load.py`, `tends`): on the first afternoon of a week whose herb bed is not yet
tended, while `Source` would take it, it tends the bed before anything else (`engine/supply/bed.py`). Otherwise it plays
as `player` does. It keys on the bed's own refusal, never on a day number."""

import functools
import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Slot, Source, State, World, sourceable

from . import Player


def tending_weekly(player: Player) -> Player:
    """`player`, tending the herb bed once a week as soon as it can."""

    @functools.wraps(player)
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if state.slot is Slot.AFTERNOON:
            bed = next((s for s in sourceable(state, world) if s.supply.kind == "herb_bed"), None)
            if bed is not None:
                return Source(bed.id)
        return player(state, library, world, rng)
    return chooser
