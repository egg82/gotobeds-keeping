"""A seeded run: a player plays the content through the engine until a target day, every invariant checked as it goes.
A run whose shopkeeper walks into the marsh ends there: the game is over, and every later command is refused."""

import random
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, State, new_game, walked_into_marsh

from .players import PLAYERS, Player, every_command
from .readout import Readout
from .replay import check_replay
from .step import attempt
from .violation import NO_SOFTLOCK, Violation

MAX_STEPS = 4000
"""Accepted commands a run may take before it is called stuck."""
RETRIES = 8
"""Times a player may choose again after the engine refuses its choice."""


@dataclass(frozen=True)
class Failure:
    """A broken invariant with what reproduces it: the seed, the player and the command log up to and including the break."""
    seed: int
    player: str
    violation: Violation
    log: tuple[Command, ...]


@dataclass(frozen=True)
class Run:
    seed: int
    player: str
    target_day: int
    state: State
    log: tuple[Command, ...]
    failures: tuple[Failure, ...]
    readout: Readout
    refused: int
    """Commands the engine refused along the way (not an invariant: the player is allowed to try)."""


def _advance(state: State, library: Library, player: Player, rng: random.Random) -> tuple[Command | None, State | None, list[Violation], int]:
    world = library.world()
    refused = 0
    choices = (player(state, library, world, rng) for _ in range(RETRIES))
    for command in (*choices, *every_command(state, library, world)):
        after, bad = attempt(state, command, world)
        if after is not None or bad:
            return command, after, bad, refused
        refused += 1
    return None, None, [Violation(NO_SOFTLOCK, f"no command is accepted on day {state.day} {state.slot.value}")], refused


def play(library: Library, seed: int, player: str, target_day: int, max_steps: int = MAX_STEPS,
         using: Player | None = None) -> Run:
    """`player` plays from a new game with `seed` until `target_day` is reached, the shopkeeper walks into the marsh, or a
    check fails. Deterministic: the same arguments give the same run. Reaching the target (or the walk) within `max_steps`
    is itself the progress invariant. `using`, when
    given, chooses the commands in place of `PLAYERS[player]`, and `player` only names the run."""
    chooser = using if using is not None else PLAYERS[player]
    world = library.world()
    rng = random.Random(f"{seed}:{player}")
    state = new_game(seed, world)
    log: list[Command] = []
    found: list[Violation] = []
    readout, refused = Readout(), 0
    readout.reach(state, world)
    for _ in range(max_steps):
        if state.day >= target_day or found or walked_into_marsh(state):
            break
        command, after, found, spent = _advance(state, library, chooser, rng)
        refused += spent
        if command is not None and (after is not None or found):
            log.append(command)
        if after is not None and command is not None:
            readout.record(state, after, world, command)
            state = after
            readout.reach(state, world)
    if not found and state.day < target_day and not walked_into_marsh(state):
        found = [Violation(NO_SOFTLOCK, f"day {target_day} not reached in {max_steps} steps, on day {state.day}")]
    if not found:
        found = check_replay(seed, log, world, state)
    failures = tuple(Failure(seed, player, v, tuple(log)) for v in found)
    return Run(seed, player, target_day, state, tuple(log), failures, readout, refused)
