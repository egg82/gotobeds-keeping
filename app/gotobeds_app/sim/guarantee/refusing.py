"""The refuse-everything run (docs/decisions/counter.md, "An ordinary customer let down is echoed"): a player who turns away
every pool customer all year, checked at every step for the echoes' promises. A day shows at most `echoes.per_day` pool
echoes, a villager gets at most `echoes.per_season` of one result in a season, and no echo scene or line is shown twice.
Run on its own (`python -m gotobeds_app.sim --refusing`), not in the sweep or the nightly."""

import random
from collections import Counter
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Next, State, World, counter
from gotobeds_app.engine.content import PoolEchoes
from gotobeds_app.engine.counter.lapsing.pool_echo import ailment, dropped, pool_scenes, window
from gotobeds_app.engine.standing.first_case import season_start

from ..players import PLAYERS, Player
from ..run import Failure, Run, play, steps
from ..violation import POOL_ECHOES, Violation

NAME = "refusing"


def refusing(base: Player) -> Player:
    """`base`, but every pool customer at the counter is sent away."""
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        beat, pool = counter(state, world), world.content.customers
        return Next() if pool is not None and beat in pool.visits else base(state, library, world, rng)
    return player


@dataclass(frozen=True)
class Echoes:
    """What a run showed, in numbers."""
    shown: int
    most_in_a_day: int
    most_per_season: int
    repeated: int
    held: int
    dropped: int
    problems: tuple[str, ...]


def _rule(world: World) -> PoolEchoes:
    pool = world.content.customers
    assert pool is not None and pool.echoes is not None
    return pool.echoes


def _lines(world: World) -> dict[str, tuple[str, ...]]:
    return {s.id: s.lines for s in world.content.scenes}


def dropped_count(run: Run, world: World) -> int:
    """The endings whose echo's window passed unshown over `run`'s steps."""
    return sum(len(dropped(before, after, world)) for before, after in steps(run, world) if after is not None)


def read(run: Run, world: World, gone: int) -> Echoes:
    """Read `run`'s shown echoes (appended in order, each with its day) against the pool's rules; `gone` is its endings
    dropped."""
    rule, scenes, lines = _rule(world), pool_scenes(world), _lines(world)
    problems: list[str] = []
    final = run.state
    days = Counter(day for _, day in final.pool_echoes)
    problems += [f"day {day}: {n} pool echoes shown" for day, n in days.items() if n > rule.per_day]
    ids = Counter(scene for scene, _ in final.pool_echoes)
    said = Counter(line for scene, _ in final.pool_echoes for line in lines[scene])
    repeated = sum(n - 1 for n in ids.values()) + sum(n - 1 for n in said.values() if n > 1)
    problems += [f"{scene} shown {n} times" for scene, n in ids.items() if n > 1]
    problems += [f"a line of an echo shown {n} times" for n in said.values() if n > 1]
    seasons = Counter((scenes[scene][0], scenes[scene][2], result, season_start(world, day))
                      for scene, day in final.pool_echoes for result in scenes[scene][1])
    problems += [f"{who} {result} shown {n} times in the season from day {start}" for (who, _, result, start), n in seasons.items()
                 if n > rule.per_season]
    return Echoes(len(final.pool_echoes), max(days.values(), default=0),
                  max(seasons.values(), default=0), repeated, _held(final, world), gone, tuple(problems))


def _held(state: State, world: World) -> int:
    """The echoes shown on a later day of their ending's window than its first, each read against the latest ending of its
    villager and result whose window held the day (the one `pool_state` answers)."""
    rule, scenes, by_id = _rule(world), pool_scenes(world), world.content.visit_by_id
    held = 0
    for scene, day in state.pool_echoes:
        who, results, of = scenes[scene]
        first = next((days[0] for visit, result, since in reversed(state.let_down)
                      if by_id[visit].villager == who and ailment(world, visit) == of and result in results
                      and day in (days := window(world, since, rule))), day)
        held += day > first
    return held


def refuse_everything(library: Library, seed: int, day: int) -> tuple[Run, Echoes]:
    """The run of `seed` to `day` by `PLAYERS["diligent"]` refusing every pool customer, and what it showed."""
    run = play(library, seed, NAME, day, using=refusing(PLAYERS["diligent"]), checked=False)
    world = library.world()
    return run, read(run, world, dropped_count(run, world))


def failures(run: Run, echoes: Echoes) -> list[Failure]:
    return [Failure(run.seed, NAME, Violation(POOL_ECHOES, p), run.log) for p in echoes.problems]
