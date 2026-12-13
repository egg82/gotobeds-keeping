"""A shipped player's game as a `seeded.seed` step: the sim's player chooses each command, as it does in a sweep, until the
state is one the caller asks to stop at. A capture reaches a real night's work this way, over the shipped content."""
import random
from collections.abc import Callable
from itertools import chain

from gotobeds_app import engine
from gotobeds_app.content import Library
from gotobeds_app.sim.players import PLAYERS, every_command
from gotobeds_app.sim.run import RETRIES
from gotobeds_app.sim.step import plain

from tests.api.seeded import Step


def until(library: Library, world: engine.World, player: str, seed: int,
          stop: Callable[[engine.State], bool]) -> Step:
    """Each command `player` would choose for a save dealt `seed` (the sweep's own choice and retries), until `stop` holds."""
    chooser = PLAYERS[player]
    rng = random.Random(f"{seed}:{player}")

    def step(state: engine.State) -> engine.Command | None:
        if stop(state):
            return None
        choices = [chooser(state, library, world, rng) for _ in range(RETRIES)]
        for command in chain(choices, every_command(state, library, world)):
            if plain(state, command, world)[0] is not None:
                return command
        raise AssertionError(f"{player} has no accepted command on day {state.day}")

    return step


def lapsed_stay(library: Library, world: engine.World, visit: str) -> Step:
    """The diligent player's game, never calling `visit` back, until a night on which its lapsed working stays on the listing."""
    rng = random.Random(1)

    def step(state: engine.State) -> engine.Command | None:
        if state.slot is engine.Slot.NIGHT and any(w.visit == visit and w.stays_until for w in engine.call_work(state, world)):
            return None
        for command in chain([PLAYERS["diligent"](state, library, world, rng)], every_command(state, library, world)):
            if plain(state, command, world)[0] is None:
                continue
            return engine.EndSlot() if isinstance(command, engine.CallBack) and command.visit == visit else command
        raise AssertionError("no command is accepted")

    return step


def listed(work: Callable[[engine.State, engine.World], tuple[object, ...]], world: engine.World,
           visit: str) -> Callable[[engine.State], bool]:
    """`stop` for a night on which `work` (`engine.call_work`, `forget_work`, `release_work`) lists `visit`."""
    return lambda s: s.slot is engine.Slot.NIGHT and any(getattr(w, "visit") == visit for w in work(s, world))
