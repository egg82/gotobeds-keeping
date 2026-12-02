"""Plays each policy's runs and tallies the endings they reach (`story/reach.py`)."""

from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import World

from ..branches.routes import Route, route_player
from ..branches.steer import once_per_state, steered, stocking
from ..players import PLAYERS, Player
from ..run import Failure, play
from ..story.reach import Reach
from .aims import policy_aims
from .load import Policy, load_policies, variants


@dataclass(frozen=True)
class Measured:
    policy: Policy
    aim: str | None
    """The ending row this variant of the policy aims at, or None."""
    reach: Reach
    failures: tuple[Failure, ...]


def policy_player(world: World, policy: Policy, aim: str | None, seed: int) -> Player:
    """The player for the run of `seed`: a seeded player of the content, or the steered player of the policy's aims."""
    if policy.player is not None:
        return PLAYERS[policy.player]
    aims = policy_aims(world, policy, aim, seed)
    if policy.harmless:
        return route_player(Route(aim or "", policy.name, aims, harmless=True))
    steer = steered(aims, waits=policy.waits, walks=policy.walks)
    return once_per_state(stocking(once_per_state(steer)) if policy.stocks else steer)


def ending_day(world: World) -> int:
    """The day after the ending's: every run to it has fixed its ending."""
    return (world.content.endings.day if world.content.endings is not None else 0) + 1


def measure(library: Library, seeds: int, only: frozenset[str] | None = None) -> list[Measured]:
    """Each policy, each variant of it, played with seeds 1..`seeds` to the morning after the ending day; `only` limits it
    to those policies."""
    world, found = library.world(), list[Measured]()
    for policy in (p for p in load_policies() if only is None or p.name in only):
        for aim in variants(world, policy):
            name = policy.name if aim is None else f"{policy.name}:{aim}"
            reach, failures = Reach(), list[Failure]()
            for seed in range(1, seeds + 1):
                run = play(library, seed, name, ending_day(world), using=policy_player(world, policy, aim, seed))
                reach.add(run)
                failures += run.failures
            found.append(Measured(policy, aim, reach, tuple(failures)))
    return found
