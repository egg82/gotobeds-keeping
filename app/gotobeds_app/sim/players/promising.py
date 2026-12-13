"""The player of a policy with `promises` (`policies/load.py`): `obliging` hands over what was asked; this one takes every promise offered."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, State, World

from . import working_player
from .stocking import asking_first


@asking_first
def promising_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    return working_player(state, library, world, rng, obliging=True, promising=True)
