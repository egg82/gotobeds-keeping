"""Helpers for the engine contract tests: seeded command sequences and live play. Only the engine's exports are used."""
import random
from collections.abc import Sequence
from dataclasses import dataclass

from gotobeds_app.engine import Command, EndSlot, Refused, State, Wait
from tests.engine_contract.plain import apply, new_game

SEEDS = (0, 1, 7, 42, 2026, 123456789, -5)


def random_command(rng: random.Random) -> Command:
    """A mix of ending slots, fitting waits, zero or negative waits and waits that cannot fit."""
    roll = rng.random()
    if roll < 0.25:
        return EndSlot()
    if roll < 0.85:
        return Wait(rng.randint(1, 4))
    return Wait(rng.randint(-3, 9))


def random_commands(n: int, length: int) -> list[Command]:
    rng = random.Random(n)
    return [random_command(rng) for _ in range(length)]


@dataclass
class Play:
    """One live run: the accepted commands, each refusal's reason, and every state seen (first is the new game)."""

    seed: int
    accepted: list[Command]
    refusals: list[tuple[Command, str]]
    states: list[State]

    @property
    def final(self) -> State:
        return self.states[-1]


def play_live(seed: int, commands: Sequence[Command]) -> Play:
    state = new_game(seed)
    run = Play(seed, [], [], [state])
    for command in commands:
        try:
            state = apply(state, command)
        except Refused as refused:
            run.refusals.append((command, refused.reason))
            continue
        run.accepted.append(command)
        run.states.append(state)
    return run
