"""A run's log replays to the run's state, and so does a save's snapshot at any point of it with the log's tail."""

from collections.abc import Sequence

from gotobeds_app.engine import Command, Refused, State, World, apply, from_wire, new_game, replay, state_from_wire, state_to_wire, to_wire

from .violation import REPLAY, Violation

SNAPSHOT_EVERY = 5


def check_replay(seed: int, log: Sequence[Command], world: World, final: State) -> list[Violation]:
    """`replay` of the log gives `final` exactly, every command survives its stored wire form, and so does the state
    after every SNAPSHOT_EVERY-th command and the last: a snapshot read back there, with the rest of the log replayed
    from it, gives `final` (shown outright from the midpoint; elsewhere it follows from the state surviving, `apply`
    being pure). Not every state: reading each back costs a seeded run about a tenth more."""
    found = [Violation(REPLAY, f"command {i} changes through its wire form") for i, c in enumerate(log) if from_wire(*to_wire(c)) != c]
    states = [new_game(seed, world)]
    try:
        for command in log:
            states.append(apply(states[-1], command, world))
    except Refused as refused:
        return [*found, Violation(REPLAY, f"the log is refused on replay as {refused.reason}")]
    if states[-1] != final:
        found.append(Violation(REPLAY, f"the replay of {len(log)} commands is not the state reached"))
    found += [Violation(REPLAY, f"the state after {i} commands changes through its stored form")
              for i, s in enumerate(states) if (i % SNAPSHOT_EVERY == 0 or i == len(log)) and state_from_wire(state_to_wire(s)) != s]
    middle = len(log) // 2
    if replay(seed, log[middle:], world, start=state_from_wire(state_to_wire(states[middle]))) != final:
        found.append(Violation(REPLAY, f"a snapshot after {middle} commands and the rest of the log is not the state reached"))
    return found
