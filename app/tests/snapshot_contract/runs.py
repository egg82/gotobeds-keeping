"""Reachable states for the snapshot contract: the simulator's players play the shipped content, and every state on the
way is kept, so a test takes a snapshot at any point of a real log. Built once per process, with no invariant checked on
the way: the sim tests check those."""
from dataclasses import dataclass, fields, replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim import play

WALKS = ((1, "diligent", 40), (2, "obliging", 100), (3, "random", 80), (5, "obliging", 200))
"""Seed, player and the day to play to. The last walk is named first (`Name` is only accepted as a save's first command)
and reaches an ending; every walk draws from the shuffle bags, as each done slot it ends closes on a vignette."""


@dataclass(frozen=True)
class Walk:
    seed: int
    log: tuple[engine.Command, ...]
    states: tuple[engine.State, ...]
    """`states[k]` is the state after the log's first k commands; `states[0]` is the new game."""


@cache
def world() -> engine.World:
    return shipped().world()


@cache
def walk(seed: int, player: str, day: int) -> Walk:
    log = play(shipped(), seed, player, day, checked=False).log
    if seed == WALKS[-1][0]:
        log = (engine.Name("Ada", "they"), *log)
    states = [engine.new_game(seed, world())]
    for command in log:
        states.append(engine.apply(states[-1], command, world()))
    return Walk(seed, log, tuple(states))


def reached(w: Walk) -> set[str]:
    """The State fields some state of the walk holds other than as the new game does."""
    return {f.name for s in w.states for f in fields(s) if getattr(s, f.name) != getattr(w.states[0], f.name)}


def filled(state: engine.State) -> engine.State:
    """The state with the fields no walk reaches set by hand: shaped like the engine's own values, not reached by play."""
    return replace(state, coming=(engine.Coming(4, "a-forager", True), engine.Coming(9, "another")), clues=(("shelf", 2),),
                   kept_label="kept", forgot_ebba=True, earned_name=True, next_up=("a-scene", "a-visit"),
                   introducing=True, introduced=(("an-intro", 2, engine.Slot.NIGHT),))
