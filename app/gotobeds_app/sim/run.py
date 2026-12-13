"""A seeded run: a player plays the content through the engine until a target day, or until play is over (the ending's
end card, `engine/endings/close.py`), every invariant checked as it goes."""

import random
from dataclasses import dataclass
from collections.abc import Iterator
from itertools import chain

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Refused, State, World, apply, last_slot, new_game, over

from .players import PLAYERS, Player, every_command
from .players.declining import plain as engine_command
from .readout import Readout
from .replay import check_replay
from .sweep.shard import owned
from .collected import Collected
from .guarantee import accepted
from .showings import Showings
from .step import attempt, plain
from .story.echo_weeks import check_echo_weeks
from .violation import CUSTOMER_REPEAT, CUSTOMER_ROUND, END_CARD, NO_SOFTLOCK, Violation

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


_trail: list[tuple[Run, tuple[State, tuple[State | None, ...]]]] = []
"""The last run `play` finished in this process, with the states it passed through."""


def steps(run: Run, world: World) -> Iterator[tuple[State, State | None]]:
    """Each command of `run`'s log as the state before it and the state after it (None after one the engine refuses,
    which ends the run). Kept from the playing when `run` is the last run played in this process, so a judge reading a
    run where it was played does not replay it; replayed otherwise."""
    kept = _trail[0][1] if _trail and _trail[0][0] is run else None
    state = new_game(run.seed, world) if kept is None else kept[0]
    for i, command in enumerate(run.log):
        try:
            after = apply(state, command, world) if kept is None else kept[1][i]
        except Refused:
            after = None
        yield state, after
        if after is None:
            return
        state = after


def _advance(state: State, library: Library, world: World, player: Player, rng: random.Random,
             checked: bool) -> tuple[Command | None, State | None, list[Violation], int]:
    refused = 0
    choices = [player(state, library, world, rng) for _ in range(RETRIES)]  # every retry is asked: each may draw from `rng`
    for command in chain(choices, every_command(state, library, world)):
        after, bad = (attempt if checked else plain)(state, engine_command(command), world)
        if after is not None or bad:
            return command, after, bad, refused
        refused += 1
    return None, None, [Violation(NO_SOFTLOCK, f"no command is accepted on day {state.day} {state.slot.value}")], refused


def _past_the_close(state: State, world: World) -> list[Violation]:
    """A run that played on past its ending's closing slot with no end card, since play there should have stopped."""
    ending = None if state.ending is None or world.content.endings is None else \
        next((e for e in world.content.endings.endings if e.id == state.ending.id), None)
    last = None if ending is None else last_slot(state, world, ending)
    if last is None or state.day <= last[0] or over(state, world):
        return []
    return [Violation(END_CARD, f"{ending.id if ending else '-'} played on past its closing on day {last[0]} with no end card")]


def play(library: Library, seed: int, player: str, target_day: int, max_steps: int = MAX_STEPS,
         using: Player | None = None, checked: bool | range = True, forks: bool = False) -> Run:
    """`player` plays from a new game with `seed` until `target_day` is reached or a check fails. Deterministic: the same
    arguments give the same run. Reaching the target within `max_steps` is itself the progress invariant. `using`, when
    given, chooses the commands in place of `PLAYERS[player]`, and `player` only names the run. `checked` says which steps
    have their invariants checked: all of them and the log replayed at the end (True), none (False), or those taken
    on the days of a range, with no replay (`check_replay` of the run's log is the caller's). The same run is played
    whichever they are, since the choices never depend on the checks, so a caller can leave the checks to the sweep
    and the route floor, which play it checked, or split them across tests. `forks` also forks each checked step that
    accepts a commission and fails one its fork can't finish alone (`guarantee/`): the policies' runs, the imperfect
    players' and the seeded sweep's."""
    if checked is True and not owned(seed, player):
        checked = False
    chooser = using if using is not None else PLAYERS[player]
    world = library.world()
    rng = random.Random(f"{seed}:{player}")
    state = start = new_game(seed, world)
    log: list[Command] = []
    afters: list[State | None] = []
    found: list[Violation] = []
    readout, refused = Readout(), 0
    readout.reach(state, world)
    showings, collected = Showings(), Collected()
    for _ in range(max_steps):
        if state.day >= target_day or found or (state.ending is not None and over(state, world)):
            break
        on = checked is True or (checked is not False and state.day in checked)
        chosen, after, found, spent = _advance(state, library, world, chooser, rng, on)
        command = None if chosen is None else engine_command(chosen)
        refused += spent
        if command is not None and (after is not None or found):
            log.append(command)
            afters.append(after)
        if after is not None and command is not None:
            readout.record(state, after, world, command)
            readout.lapses.decline(state, world, chosen)
            missed = readout.misses.record(state, after, world, command)
            seen = showings.record(after, world) + collected.record(state, after, world) + missed
            if forks and on:
                forked = accepted(state, after, library, world)
                seen += forked.violations
                readout.exempt_book += forked.exempt
            found = [*found, *seen] if on else found
            state = after
            readout.reach(state, world)
    if not found and readout.rounds.jumped:
        found = [Violation(CUSTOMER_ROUND, f"{readout.rounds.jumped} customers came again before a villager with visits left came once")]
    if not found and readout.rounds.repeated:
        found = [Violation(CUSTOMER_REPEAT, f"{readout.rounds.repeated} customers came again while an unseen visit of the season was left")]
    if not found and checked is True:
        found = check_echo_weeks(library, readout, state)
    if not found and state.day < target_day and not (state.ending is not None and over(state, world)):
        found = [Violation(NO_SOFTLOCK, f"day {target_day} not reached in {max_steps} steps, on day {state.day}")]
    if not found:
        found = _past_the_close(state, world)
    if not found and checked is True:
        found = check_replay(seed, log, world, state)
    failures = tuple(Failure(seed, player, v, tuple(log)) for v in found)
    run = Run(seed, player, target_day, state, tuple(log), failures, readout, refused)
    _trail[:] = [(run, (start, tuple(afters)))]
    return run
