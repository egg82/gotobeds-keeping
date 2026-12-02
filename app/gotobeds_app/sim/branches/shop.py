"""The shop invariant (docs/decisions.md, "The shop is reached by never opening the back room"): one seeded player who
never opens the back room (no threading, keeping, releasing, calling back or forgetting) reaches The shop on the ending
day, every other invariant held. Content that ever forces a working fails it: a working on the save, or any ending
but the shop. The shop's reach target stays null; its reach is a readout under every policy (`policies/`)."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Burn, CallBack, Command, EndSlot, Renew, State, Thread, Unthread, World

from ..players import diligent_player
from ..run import Failure, play
from ..violation import SHOP_REACHED, Violation

BACK_ROOM = (Thread, Renew, Unthread, CallBack, Burn)
"""The commands that open the back room: each one is a working."""
PLAYER = "shop"


def shut_door(state: State, library: Library, world: World, rng: random.Random) -> Command:
    """The `diligent` player, who ends the slot in place of any working."""
    command = diligent_player(state, library, world, rng)
    return EndSlot() if isinstance(command, BACK_ROOM) else command


def check_shop(library: Library, seed: int = 1, day: int | None = None) -> tuple[Failure, ...]:
    """Plays `seed` with the shut-door player to `day` (default: the morning after the ending day): each invariant it
    broke, or a working on the save, or, once the ending day has come, an ending that is not the shop."""
    endings = library.content.endings
    after = (endings.day if endings is not None else 0) + 1
    target = after if day is None else day
    run = play(library, seed, PLAYER, target, using=shut_door)
    if run.failures:
        return run.failures
    state = run.state
    detail = None
    if state.workings:
        detail = f"{len(state.workings)} workings on a save that never opened the back room"
    elif state.day >= after and (state.ending is None or state.ending.kind != "shop"):
        detail = f"ending {state.ending.id if state.ending is not None else 'none'} reached, not the shop"
    return () if detail is None else (Failure(seed, PLAYER, Violation(SHOP_REACHED, detail), run.log),)
