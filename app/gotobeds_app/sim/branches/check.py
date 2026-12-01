"""Every branch is reachable and none softlocks: for each visit or scene with a `when`, placed on a played day, and for
each state its `when` names, a steered run plays the beat it waits on into that state (and, when that beat has a
`when` of its own, the beat that one waits on into its first state, and so on up the chain) and plays on to the day
after the gated beat's day. The gated beat must come to the counter while the beat it waits on stands in that state,
and every invariant holds on the way. Scenes with a `trust` get one steered run per band they name (`trust.py`)."""

from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import Refused, State, When, World, apply, new_game, standing, when_of

from ..run import Failure, Run, play
from ..violation import BRANCH_REACHABLE, Violation
from .steer import Aim, steered
from .trust import trust_aims, trust_gated

SEED = 1


@dataclass(frozen=True)
class Branch:
    beat: str
    """The gated beat."""
    state: str
    """The state its `when` names that this run played toward."""
    run: Run
    came: bool
    """The gated beat came to the counter while the beat its `when` waits on stood in `state` (for a `trust` branch,
    `state` is the band, which the scene needs in order to come at all)."""
    wanted: str = "its when beat standing"

    @property
    def failures(self) -> tuple[Failure, ...]:
        if self.run.failures or self.came:
            return self.run.failures
        detail = f"{self.beat} did not come with {self.wanted} {self.state}"
        return (Failure(self.run.seed, self.run.player, Violation(BRANCH_REACHABLE, detail), self.run.log),)


def gated(world: World) -> tuple[tuple[str, int, When], ...]:
    """Each beat with a `when` that a played day places, with that day, in day then slot order."""
    out: list[tuple[str, int, When]] = []
    for d in world.content.days.played:
        for beats in d.beats.values():
            out += [(b, d.day, w) for b in beats if (w := when_of(world, b)) is not None]
    return tuple(out)


def aims(world: World, when: When, state: str) -> tuple[Aim, ...]:
    """`when`'s beat played into `state`, then up the chain of the `when`s that beat waits on, each into its first state."""
    out: list[Aim] = [(when.beat, state)]
    seen = {when.beat}
    up = when_of(world, when.beat)
    while up is not None and up.beat not in seen:
        out.append((up.beat, up.states[0]))
        seen.add(up.beat)
        up = when_of(world, up.beat)
    return tuple(out)


def _came(state: State, beat: str) -> bool:
    return any(b == beat for b, _ in state.results) or any(o.visit == beat for o in state.ledger)


def stood(world: World, run: Run, beat: str, anchor: str) -> tuple[str, ...]:
    """Where `anchor` stood just before and just after the command `beat` came in, replaying `run`; empty if it never
    came. Both, because one command (ending a slot) can let the anchor and then the beat go."""
    state = new_game(run.seed, world)
    for command in run.log:
        try:
            after = apply(state, command, world)
        except Refused:
            return ()
        if _came(after, beat):
            return (standing(state, anchor), standing(after, anchor))
        state = after
    return ()


def check_branches(library: Library, only: frozenset[str] | None = None) -> tuple[Branch, ...]:
    """One steered run per gated beat and state its `when` names; `only` limits it to those beats."""
    world = library.world()
    out: list[Branch] = []
    for beat, day, when in gated(world):
        if only is not None and beat not in only:
            continue
        for state in when.states:
            run = play(library, SEED, f"branch:{beat}:{state}", day + 1, using=steered(aims(world, when, state)))
            out.append(Branch(beat, state, run, state in stood(world, run, beat, when.beat)))
    for beat, day, gate in trust_gated(world):
        if only is not None and beat not in only:
            continue
        when = when_of(world, beat)
        also = aims(world, when, when.states[0]) if when is not None else ()
        for band in gate.bands:
            steer = steered((*trust_aims(world, gate, band, day), *also))
            run = play(library, SEED, f"trust:{beat}:{band}", day + 1, using=steer)
            out.append(Branch(beat, band, run, _came(run.state, beat), f"{gate.patron}'s trust"))
    return tuple(out)
