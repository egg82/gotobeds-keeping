"""Echoes of an ordinary customer let down (docs/decisions/counter.md, "An ordinary customer let down is echoed"): the
pool visits that ended without their remedy, and the riding scenes that say so on a later morning.

A pool visit ends without its remedy three ways, each written to `State.let_down` with the day its echo counts from:
turned away at the counter (`"left"`, the day it came), its promise let go (`"let_go"`) or lapsed (`"none"`), both its
due day. Each ending's echo may show on its window: the first played day after that day that is not quiet and not before
the pool's `echoes.from_day`, and the `echoes.hold` such days after it. A `when` on `pool` reads as the result of a
villager's latest ending whose window holds today and whose echo has not shown, or `"quiet"` when there is none, today
already showed `per_day` pool echoes, an ending is fixed, or that villager already had `per_season` echoes of that result this
season
(`State.pool_echoes`). An ending whose window passes without its echo shown is dropped (`dropped`). A scene whose `when`
has a `pool` condition is a pool echo; each one names itself `unmet`, so its line is said once a save, and the
villager's lines of one result run out. An echo counts only once shown at the counter: one let go unreached as its slot
ends is as if it never came (`unshown`), and stays due."""

from ...content import PoolEchoes
from ...passing.kept import Kept
from ...content import read_when
from ...standing.season import season_start
from ...state import State, replace
from ...world import World

POOL_STATES = ("left", "let_go", "none")
"""What a `when` on `pool` may name: the results a pool visit ends on without its remedy."""
QUIET = "quiet"
"""What a `when` on `pool` reads when no echo of that villager's is due today."""


def _customer(world: World, visit: str) -> bool:
    pool = world.content.customers
    return pool is not None and visit in pool.visits


_windows = Kept[tuple[int, PoolEchoes, str], tuple[int, ...]]()
_reads = Kept[None, dict[str, frozenset[int]]]()
_scenes = Kept[None, dict[str, tuple[str, tuple[str, ...]]]]()


def note_let_down(state: State, world: World, visit: str, result: str, since: int) -> State:
    """`state` with pool visit `visit` written as ended without its remedy on `result`, echoed from `since`; any other
    visit unchanged."""
    if not _customer(world, visit):
        return state
    return replace(state, let_down=(*state.let_down, (visit, result, since)))


def unrefused(before: State, after: State, world: World, beat: str) -> State:
    """`after`, the state `before` reached as `beat` went without reaching the counter: a pool visit never turned away
    records no `"left"`, and a pool echo never shown is `unshown`."""
    if beat in pool_scenes(world):
        return unshown(before, after, beat)
    if not _customer(world, beat):
        return after
    results = tuple(r for r in after.results[len(before.results):] if r != (beat, "left"))
    down = tuple(d for d in after.let_down[len(before.let_down):] if d[:2] != (beat, "left"))
    return replace(after, results=(*before.results, *results), let_down=(*before.let_down, *down))


def unshown(before: State, after: State, scene: str) -> State:
    """`after` with what pool echo `scene` wrote as it went unreached taken back: not seen, not counted against the caps,
    and not listed as passed, so it stays due."""
    return replace(after, results=(*before.results, *(r for r in after.results[len(before.results):] if r[0] != scene)),
                   pool_echoes=(*before.pool_echoes, *(e for e in after.pool_echoes[len(before.pool_echoes):]
                                                       if e[0] != scene)),
                   passed=tuple(b for b in after.passed if b != scene))


def window(world: World, since: int, rule: PoolEchoes, visit: str) -> tuple[int, ...]:
    """The played days, in order, an ending of `visit` echoed from `since` may show on: the first after `since`, on or
    after `rule.from_day`, that is not quiet and not `held_off` for `visit`, and the `rule.hold` such days after it; empty
    when there is none."""
    kept = _windows.of(world.content)
    key = (since, rule, visit)
    if key not in kept:
        off = held_off(world, visit)
        days = (d.day for d in world.content.days.played
                if d.day > since and d.day >= rule.from_day and not d.quiet and d.day not in off)
        kept[key] = tuple(d for _, d in zip(range(rule.hold + 1), days))
    return kept[key]


def held_off(world: World, visit: str) -> frozenset[int]:
    """The echo-pair days whose echo scenes read `visit` through a `beat` condition: its pool echoes are held off them, so
    they never contradict the pair."""
    kept = _reads.of(world.content)
    if None not in kept:
        content, reads = world.content, dict[str, frozenset[int]]()
        for d in (d for d in content.days.played if d.echo_pair):
            scenes = (content.scene_by_id.get(b) for beats in d.beats.values() for b in beats)
            for c in (c for s in scenes if s is not None and s.echo and (w := read_when(content, s)) for c in w.conditions):
                if c.beat is not None and c.beat in content.visit_by_id:
                    reads[c.beat] = reads.get(c.beat, frozenset()) | {d.day}
        kept[None] = reads
    return kept[None].get(visit, frozenset())


def pool_scenes(world: World) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Each pool echo's scene id, with the villager and the results its `pool` condition names."""
    kept = _scenes.of(world.content)
    if None not in kept:
        kept[None] = {s.id: (c.pool, c.states) for s in world.content.scenes if (w := read_when(world.content, s)) is not None
                      for c in w.conditions if c.pool is not None}
    return kept[None]


def _shown_since(state: State, world: World, villager: str, result: str, start: int) -> int:
    """How many pool echoes of `villager`'s naming `result` were shown on day `start` or later."""
    scenes = pool_scenes(world)
    return sum(1 for scene, day in state.pool_echoes if day >= start
               and scenes.get(scene, ("", ()))[0] == villager and result in scenes.get(scene, ("", ()))[1])


def _echoed(state: State, world: World, villager: str, result: str, days: tuple[int, ...]) -> bool:
    """Whether an ending of `villager`'s on `result` whose window is `days` has had its echo shown."""
    return bool(days) and _shown_since(state, world, villager, result, days[0]) > 0


def pool_state(state: State, world: World, villager: str) -> str:
    """Where a `when` on `pool` for `villager` stands today, one of `POOL_STATES` or `QUIET`."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or state.ending is not None or sum(1 for _, day in state.pool_echoes if day == state.day) >= rule.per_day:
        return QUIET
    by_id = world.content.visit_by_id
    start = season_start(world, state.day) or state.day
    for visit, result, since in reversed(state.let_down):
        if by_id[visit].villager != villager:
            continue
        days = window(world, since, rule, visit)
        if (state.day in days and not _echoed(state, world, villager, result, days)
                and _shown_since(state, world, villager, result, start) < rule.per_season):
            return result
    return QUIET


def echoing(state: State, world: World, villager: str) -> bool:
    """Whether an echo of `villager`'s is due this morning or has shown today. Their first case of the season is held
    then (`standing/first_case.py`): its line plays before the echo, and says the shop did well by them where the echo
    says it let them down. A line held on a villager's last visit of a season is lost: it answers how the season's first
    remedy went, and the case served already had its leave line."""
    scenes = pool_scenes(world)
    return (pool_state(state, world, villager) in POOL_STATES
            or any(day == state.day and scenes.get(scene, ("", ()))[0] == villager for scene, day in state.pool_echoes))


def note_echo(state: State, world: World, scene: str) -> State:
    """`state` with `scene` written as shown today when it is a pool echo."""
    if scene not in pool_scenes(world):
        return state
    return replace(state, pool_echoes=(*state.pool_echoes, (scene, state.day)))


def dropped(before: State, after: State, world: World) -> tuple[tuple[str, str, int], ...]:
    """The endings on `after.let_down` whose window's last day passed between `before` and `after` with no echo of
    theirs shown, each as (visit id, result, days held)."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or after.day == before.day:
        return ()
    by_id = world.content.visit_by_id
    out: list[tuple[str, str, int]] = []
    for visit, result, since in after.let_down:
        days = window(world, since, rule, visit)
        if days and before.day <= days[-1] < after.day and not _echoed(after, world, by_id[visit].villager, result, days):
            out.append((visit, result, len(days)))
    return tuple(out)


def held(before: State, after: State, world: World) -> tuple[tuple[str, str, int], ...]:
    """The endings on `after.let_down` whose echo was due on an echo-pair day `held_off` for its visit that passed between
    `before` and `after`, not yet shown, each as (visit id, result, that day)."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or after.day == before.day:
        return ()
    by_id = world.content.visit_by_id
    return tuple((visit, result, d) for visit, result, since in after.let_down
                 if (days := window(world, since, rule, visit))
                 and not _echoed(before, world, by_id[visit].villager, result, days)
                 for d in sorted(held_off(world, visit))
                 if since < d < days[-1] and d >= rule.from_day and before.day <= d < after.day)
