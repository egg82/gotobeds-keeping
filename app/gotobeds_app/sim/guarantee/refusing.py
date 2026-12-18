"""The refuse-everything run (docs/decisions/counter.md, "An ordinary customer let down is echoed"): a player who turns away
every pool customer all year, checked at every step for the echoes' promises. A day shows at most `echoes.per_day` pool
echoes, a villager gets at most `echoes.per_season` of one result and ailment in a season (a protected one's, the season
of its visit), no echo scene or line is shown twice, and no echo is shown on a day its villager came to the counter.
Run on its own (`python -m gotobeds_app.sim --refusing`), not in the sweep or the nightly."""

import random
from collections import Counter
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Next, State, World, counter
from gotobeds_app.engine.content import PoolEchoes
from gotobeds_app.engine.counter.lapsing.pool_echo import ailment, dropped, pool_scenes, protected, window
from gotobeds_app.engine.counter.riding import cast_of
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


def came_on(run: Run, world: World) -> dict[int, set[str]]:
    """The villagers whose beats reached the counter, by day, over `run`'s steps (a pool echo has no cast)."""
    came: dict[int, set[str]] = {}
    for before, _ in steps(run, world):
        beat = counter(before, world)
        if beat is not None:
            came.setdefault(before.day, set()).update(cast_of(world, beat))
    return came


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
    came = came_on(run, world)
    problems += [f"{scene} shown on day {day}, a day {scenes[scene][0]} came to the counter" for scene, day in final.pool_echoes
                 if scenes[scene][0] in came.get(day, ())]
    seasons = Counter((scenes[scene][0], scenes[scene][2], result, _season(final, world, scene, day))
                      for scene, day in final.pool_echoes for result in scenes[scene][1])
    problems += [f"{who} {result} shown {n} times in the season from day {start}" for (who, _, result, start), n in seasons.items()
                 if n > rule.per_season]
    return Echoes(len(final.pool_echoes), max(days.values(), default=0),
                  max(seasons.values(), default=0), repeated, _held(final, world), gone, tuple(problems))


def _ending(state: State, world: World, scene: str, day: int) -> tuple[str, str, int] | None:
    """The ending shown echo `scene` answered on `day`: of its villager and ailment, on a result it names, with a window
    holding the day, protected first, then latest (the one `pool_state` answers); None when there is none."""
    rule, (who, results, of), by_id = _rule(world), pool_scenes(world)[scene], world.content.visit_by_id
    found = [(v, r, s) for v, r, s in reversed(state.let_down) if by_id[v].villager == who and ailment(world, v) == of
             and r in results and day in window(world, s, rule, v, not protected(world, v, r))]
    return next(iter(sorted(found, key=lambda e: not protected(world, e[0], e[1]))), None)


def _season(state: State, world: World, scene: str, day: int) -> int | None:
    """The season a shown echo counts against: its visit's for a protected ending, the day's otherwise."""
    ending = _ending(state, world, scene, day)
    return season_start(world, ending[2] if ending is not None and protected(world, ending[0], ending[1]) else day)


def _held(state: State, world: World) -> int:
    """The echoes shown on a later day of their ending's window than its first."""
    held = 0
    for scene, day in state.pool_echoes:
        ending = _ending(state, world, scene, day)
        held += ending is not None and day > window(world, ending[2], _rule(world), ending[0])[0]
    return held


def refuse_everything(library: Library, seed: int, day: int) -> tuple[Run, Echoes]:
    """The run of `seed` to `day` by `PLAYERS["diligent"]` refusing every pool customer, and what it showed."""
    run = play(library, seed, NAME, day, using=refusing(PLAYERS["diligent"]), checked=False)
    world = library.world()
    return run, read(run, world, dropped_count(run, world))


def failures(run: Run, echoes: Echoes) -> list[Failure]:
    return [Failure(run.seed, NAME, Violation(POOL_ECHOES, p), run.log) for p in echoes.problems]
