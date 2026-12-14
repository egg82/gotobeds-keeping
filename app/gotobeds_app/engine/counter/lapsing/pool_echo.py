"""Echoes of an ordinary customer let down (docs/decisions/counter.md, "An ordinary customer let down is echoed"): the
pool visits that ended without their remedy, and the riding scenes that say so on a later morning.

A pool visit ends without its remedy five ways, each written to `State.let_down` with the day its echo counts from:
turned away at the counter (`"left"`, the day it came), its promise let go (`"let_go"`) or lapsed (`"none"`), both its
due day, or served the day it came with a miss for a serious case (`"missed"`) or a reply that `harms` (`"harmed"`;
docs/decisions/counter.md, "A serious case let down is echoed by its ailment"). Each ending's echo may show on its
window: the first played day after that day that is not quiet and not before the pool's `echoes.from_day`, and the `echoes.hold` such days after it. A `when` on `pool` reads as the result of a
villager's latest ending whose window holds today, whose echo has not shown and which has a scene yet to show, or `"quiet"` when there is none, today
already showed `per_day` pool echoes, an ending is fixed, or that villager already had `per_season` echoes of that result this
season
(`State.pool_echoes`). An ending whose window passes without its echo shown is dropped (`dropped`). A scene whose `when`
has a `pool` condition is a pool echo; each one names itself `unmet`, so its line is said once a save, and the
villager's lines of one result run out. An echo counts only once shown at the counter: one let go unreached as its slot
ends is as if it never came (`unshown`), and stays due.

A `pool` condition with `ailment` reads only that villager's endings of a serious case of that ailment; one without, only
their ordinary ones. An ending whose case is serious or whose reply harms is protected (`protected`): its window has no
end, so it is never dropped; its `per_season` count, per villager, ailment and result, runs over the season its visit
came in; and while one is due with a scene of it yet to show, no ordinary ending reads, so it takes the day's slot."""

from collections.abc import Iterator

from ...content import PoolEchoes, Reply, Visit, read_when
from ...passing.kept import Kept
from ...standing.season import season_start
from ...state import State, replace
from ...world import World

POOL_STATES = ("left", "let_go", "none", "missed", "harmed")
"""What a `when` on `pool` may name: the results a pool visit ends on without its remedy."""
QUIET = "quiet"
"""What a `when` on `pool` reads when no echo of that villager's is due today."""


def _customer(world: World, visit: str) -> bool:
    pool = world.content.customers
    return pool is not None and visit in pool.visits


_windows = Kept[tuple[int, PoolEchoes, str, bool], tuple[int, ...]]()
_reads = Kept[None, dict[str, frozenset[int]]]()
_scenes = Kept[None, dict[str, tuple[str, tuple[str, ...], str | None]]]()
_ailments = Kept[str, str | None]()


def note_let_down(state: State, world: World, visit: str, result: str, since: int) -> State:
    """`state` with pool visit `visit` written as ended without its remedy on `result`, echoed from `since`; any other
    visit unchanged."""
    if not _customer(world, visit):
        return state
    return replace(state, let_down=(*state.let_down, (visit, result, since)))


def note_served(state: State, world: World, visit: Visit, reply: Reply | None) -> State:
    """`state` with pool visit `visit`, served `reply`, written as let down `"harmed"` when the reply `harms`, or
    `"missed"` when its case is serious and the reply does not meet the real problem; from today."""
    if reply is None or visit.case is None:
        return state
    result = "harmed" if reply.harms else "missed" if not reply.met and world.cases[visit.case].ailment else None
    return state if result is None else note_let_down(state, world, visit.id, result, state.day)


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


def window(world: World, since: int, rule: PoolEchoes, visit: str, held: bool = True) -> tuple[int, ...]:
    """The played days, in order, an ending of `visit` echoed from `since` may show on: the first after `since`, on or
    after `rule.from_day`, that is not quiet and not `held_off` for `visit`, and the `rule.hold` such days after it
    (every such day after it when not `held`); empty when there is none."""
    kept = _windows.of(world.content)
    key = (since, rule, visit, held)
    if key not in kept:
        off = held_off(world, visit)
        days = (d.day for d in world.content.days.played
                if d.day > since and d.day >= rule.from_day and not d.quiet and d.day not in off)
        kept[key] = tuple(d for _, d in zip(range(rule.hold + 1), days)) if held else tuple(days)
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


def pool_scenes(world: World) -> dict[str, tuple[str, tuple[str, ...], str | None]]:
    """Each pool echo's scene id, with the villager, the results and the ailment (None: ordinary) its `pool` condition
    names."""
    kept = _scenes.of(world.content)
    if None not in kept:
        kept[None] = {s.id: (c.pool, c.states, c.ailment) for s in world.content.scenes
                      if (w := read_when(world.content, s)) is not None for c in w.conditions if c.pool is not None}
    return kept[None]


def ailment(world: World, visit: str) -> str | None:
    """The ailment of pool visit `visit`'s case (`Diagnosis.ailment`); None for an ordinary one."""
    kept = _ailments.of(world.content, world.cases)
    if visit not in kept:
        case = world.content.visit_by_id[visit].case
        kept[visit] = None if case is None else world.cases[case].ailment
    return kept[visit]


def protected(world: World, visit: str, result: str) -> bool:
    """Whether the ending of pool visit `visit` on `result` has a protected echo: its case is serious, or its reply
    harms."""
    return result == "harmed" or ailment(world, visit) is not None


def _shown_since(state: State, world: World, key: tuple[str, str | None], result: str, start: int) -> int:
    """How many pool echoes of `key`'s villager and ailment naming `result` were shown on day `start` or later."""
    scenes = pool_scenes(world)
    return sum(1 for scene, day in state.pool_echoes if day >= start and scene in scenes
               and (scenes[scene][0], scenes[scene][2]) == key and result in scenes[scene][1])


def _echoed(state: State, world: World, key: tuple[str, str | None], result: str, days: tuple[int, ...]) -> bool:
    """Whether an ending of `key`'s villager and ailment on `result` whose window is `days` has had its echo shown."""
    return bool(days) and _shown_since(state, world, key, result, days[0]) > 0


def _count_from(state: State, world: World, rule: PoolEchoes, ending: tuple[str, str, int]) -> int:
    """The day a protected ending's per-season count runs from: the first day of the window of the earliest ending of
    its villager, ailment and result whose visit fell in the same season."""
    by_id, (visit, result, since) = world.content.visit_by_id, ending
    key, season = (by_id[visit].villager, ailment(world, visit)), season_start(world, since)
    first, start = next((v, s) for v, r, s in state.let_down if r == result
                        and (by_id[v].villager, ailment(world, v)) == key and season_start(world, s) == season)
    days = window(world, start, rule, first)
    return days[0] if days else start


def _due(state: State, world: World, rule: PoolEchoes) -> Iterator[tuple[tuple[str, str | None], str, str]]:
    """The endings whose window holds today, whose echo has not shown and whose season has room, latest first, each as
    (its villager and ailment, visit id, result)."""
    by_id, start = world.content.visit_by_id, season_start(world, state.day) or state.day
    for visit, result, since in reversed(state.let_down):
        key, safe = (by_id[visit].villager, ailment(world, visit)), protected(world, visit, result)
        days = window(world, since, rule, visit, not safe)
        if state.day not in days or _echoed(state, world, key, result, days):
            continue
        counted = _count_from(state, world, rule, (visit, result, since)) if safe else start
        if _shown_since(state, world, key, result, counted) < rule.per_season:
            yield key, visit, result


def _playable(state: State, world: World, key: tuple[str, str | None], result: str) -> bool:
    """Whether a pool echo of `key`'s villager and ailment naming `result` is yet to be shown."""
    shown = {scene for scene, _ in state.pool_echoes}
    return any(s not in shown and (k[0], k[2]) == key and result in k[1] for s, k in pool_scenes(world).items())


_readings = Kept[None, dict[tuple[str, str | None], str]]()


def _read(state: State, world: World, rule: PoolEchoes) -> dict[tuple[str, str | None], str]:
    """Today's reading for each villager and ailment with an ending due and a scene yet to show: its protected ending's
    result when there is one, else its latest ordinary one's with a scene yet to show, which reads only while no protected
    one of anyone's is."""
    kept = _readings.of(state, world)
    if None not in kept:
        ahead: dict[tuple[str, str | None], str] = {}
        plain: dict[tuple[str, str | None], str] = {}
        for key, visit, result in _due(state, world, rule):
            if _playable(state, world, key, result):
                (plain if not protected(world, visit, result) else ahead).setdefault(key, result)
        kept[None] = {**({} if ahead else plain), **ahead}
    return kept[None]


def _today(state: State, world: World) -> dict[tuple[str, str | None], str]:
    """Today's readings (`_read`), or none when the pool has no echoes, an ending is fixed or today already showed
    `per_day` pool echoes."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or state.ending is not None or sum(1 for _, day in state.pool_echoes if day == state.day) >= rule.per_day:
        return {}
    return _read(state, world, rule)


def pool_state(state: State, world: World, villager: str, of: str | None = None) -> str:
    """Where a `when` on `pool` for `villager` stands today, one of `POOL_STATES` or `QUIET`: read over their endings
    of ailment `of`, or their ordinary ones when None. A protected ending due with a scene yet to show reads first; an
    ordinary one reads only while no such ending, of anyone's, is due."""
    return _today(state, world).get((villager, of), QUIET)


def echoing(state: State, world: World, villager: str) -> bool:
    """Whether an echo of `villager`'s, of any ailment or none, is due this morning or has shown today. Their first case
    of the season is held then (`standing/first_case.py`): its line plays before the echo, and says the shop did well by
    them where the echo says it let them down. A line held on a villager's last visit of a season is lost: it answers how
    the season's first remedy went, and the case served already had its leave line."""
    scenes = pool_scenes(world)
    return (any(who == villager for who, _ in _today(state, world))
            or any(day == state.day and scenes.get(scene, ("", ()))[0] == villager for scene, day in state.pool_echoes))


def note_echo(state: State, world: World, scene: str) -> State:
    """`state` with `scene` written as shown today when it is a pool echo."""
    if scene not in pool_scenes(world):
        return state
    return replace(state, pool_echoes=(*state.pool_echoes, (scene, state.day)))


def dropped(before: State, after: State, world: World) -> tuple[tuple[str, str, int], ...]:
    """The endings on `after.let_down` whose window's last day passed between `before` and `after` with no echo of
    theirs shown, each as (visit id, result, days held); a protected one is never dropped."""
    pool = world.content.customers
    rule = None if pool is None else pool.echoes
    if rule is None or after.day == before.day:
        return ()
    by_id = world.content.visit_by_id
    out: list[tuple[str, str, int]] = []
    for visit, result, since in after.let_down:
        if protected(world, visit, result):
            continue
        days = window(world, since, rule, visit)
        key = (by_id[visit].villager, ailment(world, visit))
        if days and before.day <= days[-1] < after.day and not _echoed(after, world, key, result, days):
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
                 if (days := window(world, since, rule, visit, not protected(world, visit, result)))
                 and not _echoed(before, world, (by_id[visit].villager, ailment(world, visit)), result, days)
                 for d in sorted(held_off(world, visit))
                 if since < d < days[-1] and d >= rule.from_day and before.day <= d < after.day)
