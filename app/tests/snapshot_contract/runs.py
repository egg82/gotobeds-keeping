"""Reachable states for the snapshot contract: the simulator's players play the shipped content, and every state on the
way is kept, so a test takes a snapshot at any point of a real log. Built once per process, with no invariant checked on
the way: the sim tests check those."""
import random
from dataclasses import dataclass, fields, replace
from functools import cache

import pytest

from gotobeds_app import engine
from gotobeds_app.content import Library
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import pinned
from gotobeds_app.sim.players import PLAYERS, Player
from gotobeds_app.sim.run import steps

WALKS = ((1, "diligent", 40), (2, "obliging", 100), (3, "random", 80), (5, "obliging", 200))
"""Seed, player and the day to play to. The last walk is named first (`Name` is only accepted as a save's first command)
and reaches an ending; every walk draws from the shuffle bags, as each done slot it ends closes on a vignette."""
WALK_CASES = (*WALKS[:-1], pytest.param(WALKS[-1], marks=pytest.mark.nightly))
"""`WALKS` as test parameters: the last one plays 450 commands to an ending, about as long as the 6 s timeout allows at CI's
speed, so the nightly plays it (docs/engineering/writing-code.md, "Scope and test budget") and a pull request the others."""
TO_THE_MARSH = (("bryony_keep_gran", "bryony_asked"), ("wat_sedge_rings", "alms_lapse"))
"""The last walk's story picks: Bryony asked for Gran's keeping, so she asks again at seventeen and the keeping the obliging
player takes then brings the years to the walk into the marsh; and Wat's three rings give way at the almswoman's, so the
ferryman's and the girl's are renewed and add their years too (letting the ferryman's go leaves the walk short of the
marsh). Named, not left to the seed's random stream, which moves with any change in the commands before."""


@dataclass(frozen=True)
class Walk:
    seed: int
    log: tuple[engine.Command, ...]
    states: tuple[engine.State, ...]
    """`states[k]` is the state after the log's first k commands; `states[0]` is the new game."""


@cache
def world() -> engine.World:
    return shipped().world()


def named_first(player: Player) -> Player:
    """`player`, once the shopkeeper has a name: `Name` is only accepted as a save's first command, so the walk that keeps one
    takes it first, and the rest of the run is the player's own (its draws start where an unnamed run's would)."""
    def chooser(state: engine.State, library: Library, world: engine.World, rng: random.Random) -> engine.Command:
        return engine.Name("Ada", "they") if state.name is None else player(state, library, world, rng)

    return chooser


@cache
def walk(seed: int, player: str, day: int) -> Walk:
    """The states are the ones the play passed through (`steps` keeps them from the playing rather than applying the log again)."""
    using = pinned(PLAYERS[player], TO_THE_MARSH) if seed == WALKS[-1][0] else None
    run = play(shipped(), seed, player, day, using=None if using is None else named_first(using), checked=False)
    return Walk(seed, run.log, (engine.new_game(seed, world()), *(after for _, after in steps(run, world()) if after is not None)))


TO_A_PASSED_BEAT = (
    engine.Serve("bryony_gran_tired", "gran_tired", "tonic"), engine.Next(),
    engine.Serve("ivy_sleep_grief", "day_coming", "sleep_tea"), engine.Next(), engine.EndSlot(),
    engine.Trade("wilf_eels"), engine.Next(), engine.EndSlot(),
    engine.Trade("josiah_cart"), engine.Make("salt_eel", None),
    engine.Serve("nan_cough_chesty", "chesty_cough", "horehound"), engine.WaitFor("cobb"),
)
"""Seed 2's first twelve commands: the last, waiting for Cobb, leaves day 4's morning with Wilf's eel dare gone before it reached the
counter, so `State.passed` holds it. Written out, so the field's coverage does not hang on where the players' walks happen to go."""


@cache
def passed_beat_walk() -> Walk:
    states = [engine.new_game(2, world())]
    for command in TO_A_PASSED_BEAT:
        states.append(engine.apply(states[-1], command, world()))
    return Walk(2, TO_A_PASSED_BEAT, tuple(states))


def reached(w: Walk) -> set[str]:
    """The State fields some state of the walk holds other than as the new game does."""
    return {f.name for s in w.states for f in fields(s) if getattr(s, f.name) != getattr(w.states[0], f.name)}


def filled(state: engine.State) -> engine.State:
    """The state with the fields no walk reaches set by hand: shaped like the engine's own values, not reached by play."""
    return replace(state, coming=(engine.Coming(4, "a-forager", True), engine.Coming(9, "another")), clues=(("shelf", 2),),
                   kept_label="kept", forgot_ebba=True, earned_name=True, next_up=("a-scene", "a-visit"),
                   wants_passed=("a-want-scene",), passed=("a-beat",), let_go=("a-visit",),
                   stays_away=(("a-visit", 12, 0), ("another", 20, 24)),
                   bought=(("a-lot", 2),))
