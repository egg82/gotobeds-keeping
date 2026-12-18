"""Plays each policy's runs and tallies the endings they reach (`story/reach.py`)."""

from dataclasses import dataclass, field

from gotobeds_app.content import Library
from gotobeds_app.engine import World

from ..branches.routes import Route, route_player
from ..branches.steer import once_per_state, steered, stocking
from ..branches.steering.years import within_years
from ..players import PLAYERS, Player
from ..players.promising import promising_player
from ..players.exploring import exploring
from ..players.holding import holding_years
from ..players.letting_go import letting_go
from ..players.paying import paying
from ..players.securing import securing
from ..players.tending import tending_weekly
from ..branches.pool import Forked
from ..run import Failure, Run, play
from ..sweep.shard import owned
from ..story.close import Closed, close_of, missed_card
from ..story.reach import Reach
from .aims import policy_aims
from .answers import Taken, taken
from .load import Policy, load_policies, variants


@dataclass(frozen=True)
class Measured:
    policy: Policy
    aim: str | None
    """The ending row this variant of the policy aims at, or None."""
    reach: Reach
    failures: tuple[Failure, ...]
    closes: tuple[Closed, ...] = field(default=())
    """How each run's ending closed, played on from its last state to the end card (`story/close.py`)."""
    taken: Taken = field(default=Taken())
    """The visits its runs reached, the answers they took and the clues they saw (`answers.py`)."""


def policy_player(world: World, policy: Policy, aim: str | None, seed: int) -> Player:
    """The player for the run of `seed`: a seeded player of the content, or the steered player of the policy's aims,
    asked once per state since nothing around it draws from the run's `rng`."""
    player = _unpaid(world, policy, aim, seed)
    player = securing(player) if policy.secures else player
    player = letting_go(player, obliging=policy.player == "obliging") if policy.lets_go else player
    player = player if policy.pays is None else paying(player, policy.pays)
    player = player if policy.spends_from is None else holding_years(player, policy.spends_from)
    player = tending_weekly(player) if policy.tends else player
    return player if policy.promises or policy.player is not None else once_per_state(player)


def _unpaid(world: World, policy: Policy, aim: str | None, seed: int) -> Player:
    if policy.promises:
        return promising_player
    if policy.player is not None:
        return exploring(PLAYERS[policy.player], seed, dict(policy.chooses)) if policy.explores else PLAYERS[policy.player]
    aims = policy_aims(world, policy, aim, seed)
    if policy.harmless:
        return route_player(Route(aim or "", policy.name, aims, harmless=True))
    steer = steered(aims, waits=policy.waits, walks=policy.walks, delays=policy.delays)
    steer = steer if policy.walks else within_years(steer)
    return once_per_state(stocking(once_per_state(steer)) if policy.stocks else steer)


def ending_day(world: World) -> int:
    """The day after the ending's: every run to it has fixed its ending."""
    return (world.content.endings.day if world.content.endings is not None else 0) + 1


def run_name(policy: Policy, aim: str | None) -> str:
    return policy.name if aim is None else f"{policy.name}:{aim}"


def _played(library: Library, job: tuple[int, str | None, int, bool]) -> Run:
    """The run of seed `job[2]` of the variant aiming at `job[1]` of the `job[0]`th policy: an index, since a worker
    process reads the policies itself. Its invariants are checked and its acceptances forked when `job[3]`."""
    i, aim, seed, checked = job
    world, policy = library.world(), load_policies()[i]
    name = run_name(policy, aim)
    return play(library, seed, name, ending_day(world), using=policy_player(world, policy, aim, seed),
                checked=checked, forks=checked)


def measure(library: Library, seeds: int, only: frozenset[str] | None = None, jobs: int = 1,
            checked: bool = True) -> list[Measured]:
    """Each policy, each variant of it, played with seeds 1..`seeds` to the morning after the ending day, across `jobs`
    processes (`branches/pool.py`); `only` limits it to those policies. A sharded sweep plays only the runs its shard owns
    (`sweep/shard.py`), so a row's `Reach` counts those. Without `checked` the same runs are played, since no choice depends
    on a check, and neither their invariants nor their closes are checked."""
    world, policies = library.world(), load_policies()
    kept = [(i, aim) for i, p in enumerate(policies) if only is None or p.name in only for aim in variants(world, p)]
    found = {key: (Reach(), list[Failure](), list[Closed](), [Taken()]) for key in kept}
    with Forked(library, jobs) as pool:
        plays = [(i, aim, seed) for i, aim in kept for seed in range(1, seeds + 1) if owned(seed, run_name(policies[i], aim))]
        for (i, aim, _), run in zip(plays, pool.each(_played, [(*p, checked) for p in plays]), strict=True):
            found[i, aim][0].add(run)
            found[i, aim][3][0] |= taken(library, world, run)
            found[i, aim][1].extend(run.failures)
            closed = close_of(run.state, world) if checked else None
            if closed is not None:
                found[i, aim][2].append(closed)
                bad = missed_card(closed)
                found[i, aim][1].extend([Failure(run.seed, run.player, bad, run.log)] if bad is not None else [])
    return [Measured(policies[i], aim, reach, tuple(failures), tuple(closes), seen[0])
            for (i, aim), (reach, failures, closes, seen) in found.items()]
