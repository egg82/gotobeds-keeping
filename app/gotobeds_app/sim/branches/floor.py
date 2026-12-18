"""The route floor (docs/decisions/trust.md, "Every way and ending has two routes"): every ending, and every patron's
way (its finishing piece written by the ending day), is reached by a route on file (`routes.py`), and no single visit
that counts toward it is a single point of failure: for each visit a reaching route served that counts toward it, some
route with that visit let go still reaches it, every invariant held. A mix keeps a stronger floor (`best_play`): the
route that serves both its patrons for the most trust reaches it, and with any one of their visits let go still does, so
the mix does not hang on a schedule the player might not play. Which visits count depends on what reaches the target:

- a patron's way, a patron's ending or a mix: the visits of its patrons, or credited to one of them;
- Everyone else is all right: every visit whose result writes a list entry that meets a patron's fate (`fate_visits`;
  `engine/endings/fixed.py`);
- The shop: none, since it is reached by leaving work undone;
- an ending marked `exempt` (Spread thin, the marsh): none. A route on file still reaches it, but it owes no second
  route, since nobody aims for it.

A visit whose `fixed_by_date` is set never counts. A counted visit's `when` can wait on another visit's result, so each
visit that waits on, transitively and in a state the route served, is let go in turn too (`prerequisites`), though it
counts toward nothing itself: a missable visit every route passes through is a single point of failure all the same.
The search is the routes on file, each with the one visit let go: a
visit found to be a single point of failure stops being one when a route is added that reaches the target without it.
The failures known today are held in `floor_held.json`, each with its follow-up issue, a list that may only shrink: a
held failure that no longer fails is a failure too, until its line is removed."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.engine import EndingType, State, Visit, When, World, finishing_piece, standing
from gotobeds_app.engine.endings.fixed import fate_routes

from ..run import Failure, Run
from ..violation import ROUTE_FLOOR, SQUEEZE_UNRULED, Violation
from .floor_runs import Runs
from .placed import LET_GO, placed_days
from .pool import Forked
from .routes import Route, bad_aims, load_routes
from ..sweep.shard import mine, pick

HELD_FILE = Path(__file__).with_name("floor_held.json")
WAY = "way:"
"""A target naming a patron's way, `"way:wat"`; any other target is an ending id."""
LEG_SEED = 331
"""Names the split that balances the legs' time (`shard_targets`); a way plays every route, so ways are the long targets."""
UNSERVED = ("none", "left", "declined", "unmet", "open", "owed")


@dataclass(frozen=True)
class Floor:
    target: str
    beat: str | None
    """The visit let go, or None for the target reached at all."""
    saved_by: str | None
    """The route that still reached the target, or None."""
    held: int | None = None
    """The follow-up issue when this single point of failure is held in `floor_held.json`."""

    @property
    def failures(self) -> tuple[Failure, ...]:
        if self.saved_by is not None:
            stale = f"{self.target} without {self.beat} is held under #{self.held} and is reached by {self.saved_by}"
            return (_failure(stale),) if self.held is not None else ()
        if self.held is not None:
            return ()
        detail = f"{self.target} reached by no route" if self.beat is None else \
            f"{self.target} reached by no route with {self.beat} let go"
        return (_failure(detail),)


@dataclass(frozen=True)
class Checked:
    floors: tuple[Floor, ...]
    broken: tuple[Failure, ...]
    """Each invariant a route's run broke, a let-go run's included, and each route aiming at what content lacks, or a
    held line no longer checked."""
    runs: int
    squeezed: int = 0
    """Runs in which a promise with nothing set aside owed a remedy another promise held a unit of, and no move to it was
    offered (`Readout.contested`). Any is a failure: a unit set aside moves between promises for one remedy, so a squeeze
    without that move leaves the player no way to settle who it is for (docs/decisions/counter.md, "A promised remedy is set
    aside, and collected")."""

    @property
    def failures(self) -> tuple[Failure, ...]:
        squeeze = () if not self.squeezed else (Failure(0, "floor", Violation(SQUEEZE_UNRULED, (
            f"{self.squeezed} of {self.runs} floor runs had a promise owing a remedy another promise held a unit of, with no "
            "move offered to it; a unit set aside moves between promises for one remedy "
            "(docs/decisions/counter.md, \"A promised remedy is set aside, and collected\")")),
            ()),)
        return self.broken + tuple(x for f in self.floors for x in f.failures) + squeeze


def _failure(detail: str) -> Failure:
    return Failure(0, "floor", Violation(ROUTE_FLOOR, detail), ())


def targets(world: World) -> tuple[str, ...]:
    endings = world.content.endings
    rows = tuple(e.id for e in endings.endings) if endings is not None else ()
    ways = tuple(WAY + v.id for v in world.content.villagers if v.role == "patron" and finishing_piece(world, v.id))
    return rows + ways


def shard_targets(world: World) -> frozenset[str]:
    """The targets this shard of a split floor judges (`sweep/shard.py`), each in one shard: a target's floors read only its
    own routes' runs, so the shards judge the floor between them with no combine. The seed only spreads the targets over
    the legs by their cost; any seed plays each target once."""
    wanted = targets(world)
    return frozenset(pick(wanted, mine([(LEG_SEED, t) for t in wanted])))


def reached(world: World, state: State, target: str) -> bool:
    if target.startswith(WAY):
        piece = finishing_piece(world, target.removeprefix(WAY))
        return piece is not None and any(x == piece.id for x, _ in state.learned)
    return state.ending is not None and state.ending.id == target


def counts_toward(world: World, target: str, visit: Visit) -> bool:
    """`visit`, served, counts toward `target` (the module's list); never for a `fixed_by_date` visit."""
    if visit.fixed_by_date or visit.kind not in LET_GO:
        return False
    row = _row(world, target)
    if row is not None and row.exempt:
        return False
    patrons = {target.removeprefix(WAY)} if row is None else set(row.patrons)
    credited = {visit.villager, *(r.credits for r in visit.on_outcome.values() if r.credits)}
    if row is None or row.kind in ("patron", "mix"):
        return bool(credited & patrons)
    if row.kind == "everyone_else":
        return visit.id in fate_visits(world, row)
    return False


def fate_visits(world: World, row: EndingType) -> frozenset[str]:
    """The visits whose result a list entry meeting one of `row`'s fates reads (`visits_behind`)."""
    return visits_behind(world, [w for fate in row.fates for w in fate_routes(world, fate.patron)])


def visits_behind(world: World, whens: list[When]) -> frozenset[str]:
    """The visits whose result one of `whens` reads: the beat it names, or, for a scene, the visits that scene's `when`
    waits on, up the chain."""
    found: set[str] = set()
    seen: set[str] = set()
    queue = list(whens)
    while queue:
        for c in queue.pop().conditions:
            beat = c.beat or ""
            if beat in world.content.visit_by_id:
                found.add(beat)
            elif beat not in seen and (scene := world.content.scene_by_id.get(beat)) is not None and scene.when:
                seen.add(beat)
                queue.append(scene.when)
    return frozenset(found)


def _row(world: World, target: str) -> EndingType | None:
    endings = world.content.endings
    return None if endings is None else next((e for e in endings.endings if e.id == target), None)


def best_play(world: World, routes: tuple[Route, ...], target: str) -> Route | None:
    """The route on file that serves both patrons of mix `target` for the most trust, or None for any other target."""
    row = _row(world, target)
    if row is None or row.kind != "mix":
        return None
    return next((r for r in routes if r.to == target and set(row.patrons) <= set(r.best)), None)


def _chosen(route: Route, visit: Visit) -> bool:
    """`route` serves `visit` by a keeping: that serve picks the schedule, so letting it go is another schedule, not a
    miss."""
    aimed = dict(route.aims).get(visit.id)
    reply = visit.on_outcome.get(aimed) if aimed is not None else None
    return reply is not None and reply.works is not None


def counting(world: World, state: State, target: str) -> tuple[str, ...]:
    """The visits placed before the ending day that `state` stands served in and that count toward `target`."""
    days = placed_days(world)
    end = world.content.endings.day if world.content.endings is not None else 0
    return tuple(v.id for v in sorted(world.content.visits, key=lambda v: days.get(v.id, end))
                 if days.get(v.id, end) < end and counts_toward(world, target, v) and standing(state, v.id) not in UNSERVED)


def prerequisites(world: World, state: State, counted: tuple[str, ...]) -> tuple[str, ...]:
    """The visits `state` stands served in that the `when` of a counted visit waits on, transitively and in order, apart
    from the counted ones: a prerequisite a route must serve, though it meets no target itself."""
    by_id = {v.id: v for v in world.content.visits}
    found: dict[str, None] = {}
    queue = list(counted)
    while queue:
        visit = by_id[queue.pop(0)]
        for c in visit.when.conditions if visit.when is not None else ():
            need = by_id.get(c.beat) if c.beat is not None else None
            if need is None or need.id in counted or need.id in found or need.fixed_by_date or need.kind not in LET_GO \
                    or standing(state, need.id) in UNSERVED:
                continue
            found[need.id] = None
            queue.append(need.id)
    return tuple(found)


def held(path: Path = HELD_FILE) -> dict[tuple[str, str], int]:
    """The held single points of failure, (target, visit) to the follow-up issue."""
    return {(str(h["target"]), str(h["beat"])): int(h["issue"]) for h in json.loads(path.read_text())["held"]}


def check_floor(library: Library, routes: tuple[Route, ...] | None = None,
                holding: dict[tuple[str, str], int] | None = None, only: frozenset[str] | None = None,
                day: int | None = None, checked: bool = True, jobs: int = 1) -> Checked:
    """One `Floor` per target reached at all, then one per visit counting toward it; `only` limits it to those targets,
    and `day`, when given, ends every run on that day in place of the morning after the ending day. `checked=False`
    plays the runs with no invariant checked (`play`), for a caller testing the floor's own rules. The runs are played
    across `jobs` processes."""
    world = library.world()
    routes = load_routes(world) if routes is None else routes
    holding = held() if holding is None else holding
    broken = [_failure(f"route {r.name} aims {bad}") for r in routes if (bad := bad_aims(world, r))]
    wanted = [t for t in targets(world) if only is None or t in only]
    floors: list[Floor] = []
    with Forked(library, jobs) as pool:
        runs = Runs(library, day, checked, pool)
        _warm(runs, world, routes, wanted)
        for target in wanted:
            floors += _target(runs, world, target, routes, holding)
    seen = {(f.target, f.beat) for f in floors}
    broken += [_failure(f"held {t} without {b} (#{i}) is no longer checked; remove it")
               for (t, b), i in holding.items() if (only is None or t in only) and (t, b) not in seen]
    broken += _unreached_best(runs, world, routes, only)
    broken += [f for run in runs.kept.values() for f in run.failures]
    squeezed = sum(run.readout.contested > 0 for run in runs.kept.values())
    return Checked(tuple(floors), tuple(broken), len(runs.kept), squeezed)


def check_best_play(library: Library, routes: tuple[Route, ...] | None = None,
                    only: frozenset[str] | None = None, checked: bool = True) -> list[Failure]:
    """The mixes (of `only`, when given) their best-play route does not reach, one run per mix; `check_floor` makes this
    check among its others. `checked=False` plays the runs with no invariant checked (`play`)."""
    world = library.world()
    return _unreached_best(Runs(library, None, checked), world, load_routes(world) if routes is None else routes, only)


def _unreached_best(runs: Runs, world: World, routes: tuple[Route, ...], only: frozenset[str] | None) -> list[Failure]:
    """Each mix (of `only`, when given) that its best-play route does not reach: the two patrons served for the most
    trust fall outside the mix's three-quarters rule, or a run broke an invariant."""
    return [_failure(f"{t} is not reached by its best-play route, {b.name}") for t in targets(world)
            if (only is None or t in only) and (b := best_play(world, routes, t)) is not None
            and not _reaches(runs, world, b, None, t)]


def _tried(world: World, routes: tuple[Route, ...], target: str) -> tuple[Route, ...]:
    return routes if target.startswith(WAY) else tuple(r for r in routes if r.to == target)


def _pools(get: Callable[[Route, str | None], Run], world: World, target: str, routes: tuple[Route, ...],
           ) -> tuple[list[Route], list[tuple[str, list[Route]]]]:
    """The routes that reach `target` unlet (`get` plays or reads each route's run), and each visit to let go with the
    routes to try, in order, for one that still reaches it."""
    good = [r for r in _tried(world, routes, target) if _ok(world, get(r, None), target)]
    best = best_play(world, routes, target)
    kept = {v.id: v for v in world.content.visits}
    firm = () if best is None or best not in good else counting(world, get(best, None).state, target)
    beats: dict[str, None] = {}
    for r in good:
        state = get(r, None).state
        counted = counting(world, state, target)
        beats.update(dict.fromkeys(counted + prerequisites(world, state, counted)))
    return good, [(beat, [best] if best is not None and beat in firm and not _chosen(best, kept[beat]) else good)
                  for beat in beats]


def _target(runs: Runs, world: World, target: str, routes: tuple[Route, ...],
            holding: dict[tuple[str, str], int]) -> list[Floor]:
    for r in _tried(world, routes, target):
        runs.run(r, None)
    good, pools = _pools(runs.run, world, target, routes)
    out = [Floor(target, None, good[0].name if good else None)]
    for beat, pool in pools:
        saved = next((r.name for r in pool if _reaches(runs, world, r, beat, target)), None)
        out.append(Floor(target, beat, saved, holding.get((target, beat))))
    return out


def _warm(runs: Runs, world: World, routes: tuple[Route, ...], wanted: list[str]) -> None:
    """Play ahead, across the pool, the runs `_target` will ask for: every route's base run, then in rounds the next
    route to try for each visit still unsaved. Each is a run a search one at a time plays too, so none is wasted."""
    runs.warm([(r, None) for t in wanted for r in _tried(world, routes, t)])
    open_ = [(t, beat, pool) for t in wanted for beat, pool in _pools(runs.peek, world, t, routes)[1]]
    for k in range(max((len(pool) for _, _, pool in open_), default=0)):
        open_ = [x for x in open_ if k < len(x[2])]
        runs.warm([(pool[k], beat) for _, beat, pool in open_])
        open_ = [(t, beat, pool) for t, beat, pool in open_ if not _ok(world, runs.peek(pool[k], beat), t)]


def _ok(world: World, run: Run, target: str) -> bool:
    return not run.failures and reached(world, run.state, target)


def _reaches(runs: Runs, world: World, route: Route, beat: str | None, target: str) -> bool:
    return _ok(world, runs.run(route, beat), target)
