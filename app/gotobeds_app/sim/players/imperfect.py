"""The imperfect players the acceptance fork also runs on (docs/decisions/principles.md, "Every shown number comes true"):
each seeded player of `PLAYERS`, playing one way a person might slip. They overcommit, neglect and drift, so their
acceptances reach states the careful players never do; the lapses they cause are theirs, and only a fork that can't
finish fails (`guarantee/`).

- `skips_bed`: leaves the herb bed untended while a remedy it owes needs what the bed brings.
- `takes_all`: takes every ask's first pick and every trade at the counter, then plays as its player.
- `waits`: where its player would end a slot, takes a wait half the time, whatever it owes."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, EndSlot, Source, State, Trade, WaitFor, World, counter, recipe_for, waitable

from . import PLAYERS, Player
from .picks import picks


def _skips_bed(base: Player) -> Player:
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = base(state, library, world, rng)
        bed = next((s for s in world.content.sourcing if s.supply.kind == "herb_bed"), None)
        if bed is None or not isinstance(command, Source) or command.sourcing != bed.id:
            return command
        brings = {x for x, _ in bed.brings}
        owed = (recipe_for(world, o.owes) for o in state.ledger if o.owes is not None and not o.set_aside)
        return EndSlot() if any(x in brings for r in owed if r is not None for x, _ in r.inputs) else command
    return player


def _takes_all(base: Player) -> Player:
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        offered = picks(state, library, world)
        if offered:
            return offered[0]
        beat = counter(state, world)
        visit = world.content.visit_by_id.get(beat) if beat is not None else None
        return Trade(beat) if visit is not None and visit.kind == "trade" and beat is not None else base(state, library, world, rng)
    return player


def _waits(base: Player) -> Player:
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = base(state, library, world, rng)
        if not isinstance(command, EndSlot) or rng.random() >= 0.5:
            return command
        listed = [w for w in waitable(state, world) if w.preview is not None]
        return WaitFor(rng.choice(listed).id) if listed else command
    return player


SLIPS = {"skips_bed": _skips_bed, "takes_all": _takes_all, "waits": _waits}

IMPERFECT: dict[str, Player] = {f"{slip}:{name}": wrap(base) for slip, wrap in SLIPS.items() for name, base in PLAYERS.items()}
"""Each slip on each seeded player, named `slip:player`."""
