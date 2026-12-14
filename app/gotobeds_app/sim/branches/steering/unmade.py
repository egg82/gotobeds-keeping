"""Steering a scene that `collects` a remedy to `"seen"`: the cast comes for one and is `"handed"` it when the shop holds
one, so the run never makes that remedy and the scene finds the shelf without."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, EndSlot, Make, State, World

from ...players import Player

Aim = tuple[str, str]


def unmade(world: World, aims: tuple[Aim, ...]) -> frozenset[str]:
    """The remedies each scene aimed `"seen"` collects."""
    scenes = world.content.scene_by_id
    return frozenset(c for b, a in aims if a == "seen" and b in scenes and (c := scenes[b].collects) is not None)


def leaving_unmade(player: Player, aims: tuple[Aim, ...]) -> Player:
    """`player`, except that where it would make a remedy `unmade` names it ends the slot instead."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        held = unmade(world, aims)
        return EndSlot() if isinstance(command, Make) and any(
            r.id == command.recipe and r.makes in held for r in world.content.recipes) else command

    return chooser
