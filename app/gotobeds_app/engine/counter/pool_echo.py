"""Echoes of an ordinary customer let down (docs/decisions/counter.md, "An ordinary customer let down is echoed"): the
pool visits that ended without their remedy, and the riding scenes that say so on a later morning.

A pool visit ends without its remedy three ways, each written to `State.let_down` with the day its echo counts from:
turned away at the counter (`"left"`, the day it came), its promise let go (`"let_go"`) or lapsed (`"none"`), both its
due day. A `when` on `pool` reads a villager's latest such ending whose echo day is today: the first played day after
that day that is not quiet and not before the pool's `echoes.from_day`. It reads as that ending's result, or `"quiet"`
when there is none, today already showed `per_day` pool echoes, or that villager already had `per_season` echoes of that
result this season (`State.pool_echoes`). A scene whose `when` has a `pool` condition is a pool echo; each one names
itself `unmet`, so its line is said once a save, and the villager's lines of one result run out."""

from ..content import PoolEchoes
from ..passing.kept import Kept
from ..standing.first_case import season_start
from ..state import State, replace
from ..world import World

POOL_STATES = ("left", "let_go", "none")
"""What a `when` on `pool` may name: the results a pool visit ends on without its remedy."""
QUIET = "quiet"
"""What a `when` on `pool` reads when no echo of that villager's is due today."""

def _customer(world: World, visit: str) -> bool:
    pool = world.content.customers
    return pool is not None and visit in pool.visits


_days = Kept[tuple[int, int], int | None]()
_scenes = Kept[None, dict[str, tuple[str, tuple[str, ...]]]]()


def note_let_down(state: State, world: World, visit: str, result: str, since: int) -> State:
    """`state` with pool visit `visit` written as ended without its remedy on `result`, echoed from `since`; any other
    visit unchanged."""
    if not _customer(world, visit):
        return state
    return replace(state, let_down=(*state.let_down, (visit, result, since)))


def unrefused(before: State, after: State, world: World, visit: str) -> State:
    """`after`, the state `before` reached as `visit` went without reaching the counter: a pool visit never turned away
    records no `"left"`."""
    if not _customer(world, visit):
        return after
    results = tuple(r for r in after.results[len(before.results):] if r != (visit, "left"))
    down = tuple(d for d in after.let_down[len(before.let_down):] if d[:2] != (visit, "left"))
    return replace(after, results=(*before.results, *results), let_down=(*before.let_down, *down))


def echo_day(world: World, since: int, rule: PoolEchoes) -> int | None:
    """The first played day after `since`, on or after `rule.from_day`, that is not quiet; None when there is none."""
    kept = _days.of(world.content)
    key = (since, rule.from_day)
    if key not in kept:
        kept[key] = next((d.day for d in world.content.days.played
                          if d.day > since and d.day >= rule.from_day and not d.quiet), None)
    return kept[key]


def pool_scenes(world: World) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Each pool echo's scene id, with the villager and the results its `pool` condition names."""
    kept = _scenes.of(world.content)
    if None not in kept:
        kept[None] = {s.id: (c.pool, c.states) for s in world.content.scenes if s.when is not None
                      for c in s.when.conditions if c.pool is not None}
    return kept[None]


def _shown(state: State, world: World, villager: str, result: str) -> int:
    """How many pool echoes of `villager`'s naming `result` came this season."""
    start = season_start(world, state.day) or state.day
    scenes = pool_scenes(world)
    return sum(1 for scene, day in state.pool_echoes if day >= start
               and scenes.get(scene, ("", ()))[0] == villager and result in scenes.get(scene, ("", ()))[1])


def pool_state(state: State, world: World, villager: str) -> str:
    """Where a `when` on `pool` for `villager` stands today, one of `POOL_STATES` or `QUIET`."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or sum(1 for _, day in state.pool_echoes if day == state.day) >= rule.per_day:
        return QUIET
    by_id = world.content.visit_by_id
    for visit, result, since in reversed(state.let_down):
        if by_id[visit].villager == villager and echo_day(world, since, rule) == state.day:
            return result if _shown(state, world, villager, result) < rule.per_season else QUIET
    return QUIET


def note_echo(state: State, world: World, scene: str) -> State:
    """`state` with `scene` written as shown today when it is a pool echo."""
    if scene not in pool_scenes(world):
        return state
    return replace(state, pool_echoes=(*state.pool_echoes, (scene, state.day)))
