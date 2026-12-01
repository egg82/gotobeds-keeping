"""A player who sits an hour in every front-room slot that offers it, then plays as `obliging`: the run behind the
vignettes' repeat readout (docs/decisions.md, "Waiting is a vignette, and the odd one is off")."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Slot, State, Wait, World, idles

from .players import PLAYERS


class Sitter:
    """One per run: it remembers the slots it has sat in."""

    def __init__(self) -> None:
        self.sat: set[tuple[int, Slot]] = set()

    def __call__(self, state: State, library: Library, world: World, rng: random.Random) -> Command:
        sit = idles(state, world)
        if sit is not None and (state.day, state.slot) not in self.sat:
            self.sat.add((state.day, state.slot))
            return Wait(sit.hours)
        return PLAYERS["obliging"](state, library, world, rng)
