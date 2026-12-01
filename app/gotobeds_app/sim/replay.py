"""A run's log replays to the run's state."""

from collections.abc import Sequence

from gotobeds_app.engine import Command, Refused, State, World, from_wire, replay, to_wire

from .violation import REPLAY, Violation


def check_replay(seed: int, log: Sequence[Command], world: World, final: State) -> list[Violation]:
    """`replay` of the log gives `final` exactly, and every command survives its stored wire form."""
    found = [Violation(REPLAY, f"command {i} changes through its wire form") for i, c in enumerate(log) if from_wire(*to_wire(c)) != c]
    try:
        again = replay(seed, log, world)
    except Refused as refused:
        return [*found, Violation(REPLAY, f"the log is refused on replay as {refused.reason}")]
    if again != final:
        found.append(Violation(REPLAY, f"the replay of {len(log)} commands is not the state reached"))
    return found
