"""Every scene that waits on an ending comes (docs/decisions/endings.md, "Once an ending is fixed, play is its own
scenes"), in the nightly simulator's own job (`--endings`). For each beat placed on a played day whose `when` names an
ending (its colouring, the patron at its door, or a fiction it carries), steered runs are played to the day after the
beat's day until one brings it. The candidates, in order:

- each route on file (`branches/routes.json`) to an ending the `when` names, a fiction naming each ending that carries it;
- with nothing ahead of the route's aims, then with the aims of the `when`'s other conditions ahead (`check.together`);
- with nothing more, then with the patron at its door, or whose way it waits on started, served for the most trust up to
  each of their visits in turn, then with both patrons of a mix it can come after held at the bond (`trust.py`);
- played as the route plays, then never paying years, then with no keeping, renewal, calling back or forgetting worked
  (a harmless route only so), then with each visit the route leaves unserved served by an outcome that owes a
  releasing, a forgetting or a keeping (the colouring follows the cost paid most often, `engine/endings/colour.py`);
- then, only when one of these has something to add, the same routes, patrons and leans again, with the scene's
  conditions steered by each of their other ways (`alternatives.py`), any ring it waits on lapsed never renewed, any
  recipe it waits on made where the day slot would end (`steer.stocking`), and the leaning toward the one colouring it
  waits on, if any (`leanings.py`), which for The shop plays every route on file with the back room shut, declining new
  promises at the counter once those broken and owed reach the most its record band allows.

Each scene of the endings' close that `judged_closes.json` lists as steered, which no day places, is searched the same way
through candidates of its own (`closes.py`) and comes only when it shows before the end card.

The first run that brings the beat is played again with every invariant checked. A beat no candidate brings fails,
unless `endings_held.json` holds it (`held.py`)."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.engine import When, World

from ..branches.check import Branch, gated, together
from ..branches.placed import LET_GO
from ..branches.pool import map_forked
from ..branches.routes import HARMFUL, UNSERVED, Route, load_routes
from ..branches.steer import Aim
from ..branches.trust import bond_aims, trust_aims
from ..run import Failure, Run, play
from ..story.close import close_of
from ..sweep.shard import grouped, mine, missed, pick
from .alternatives import alternatives
from .closes import close_candidates, closings
from .held import judged, load_held
from .judged_closes import load_judged_closes
from .parts import SPLIT_FILE, Part, PartBranch, load_split, parted
from .leanings import YEARS, Candidate, Leaning, candidate_player, leanings, recorded, to_make, unrenewed

HELD_FILE = Path(__file__).with_name("endings_held.json")
SEED = 1
OWING = ("releases", "forgets", "works")
"""The reply fields an outcome lean serves by, each the night work of one cost."""


@dataclass(frozen=True)
class Scenes:
    branches: tuple[Branch, ...]
    failures: tuple[Failure, ...]
    """Each run's broken invariants, each beat that did not come and is not held, and each stale held line."""


def ending_beats(world: World) -> tuple[tuple[str, int, When], ...]:
    """Each beat on a played day whose `when` waits on an ending, with its day."""
    return tuple((b, d, w) for b, d, w in gated(world) if any(c.on_ending for c in w.conditions))


def _endings(world: World, when: When) -> set[str]:
    """The endings `when` can come after: those every condition on an ending names."""
    rows = world.content.endings.endings if world.content.endings is not None else ()
    out = {e.id for e in rows}
    for c in when.conditions:
        out &= {c.ending} if c.ending else {c.door} if c.door else {e.id for e in rows if c.fiction in e.fiction} \
            if c.fiction else out
    return out


def _steerable(c: When) -> bool:
    return not c.on_ending and c.hold is None and c.way is None and c.ring is None and c.heavier is None and c.returned is None and c.slept is None and c.made is None and c.clue is None and c.record is None


def _prefixes(world: World, when: When, day: int) -> Iterator[tuple[Aim, ...]]:
    """Nothing, then for the patron at the door or whose way is waited on started, their first visits served for the
    most trust, one more at a time, then for each mix `when` can come after, both its patrons held at the bond."""
    yield ()
    for patron in [*(s for c in when.conditions if c.door for s in c.states),
                   *(c.way for c in when.conditions if c.way and "started" in c.states)]:
        best = trust_aims(world, patron, "close", day)
        yield from (best[:k] for k in range(1, len(best) + 1))
    rows = world.content.endings.endings if world.content.endings is not None else ()
    named = _endings(world, when)
    for mix in (e for e in rows if e.kind == "mix" and e.id in named):
        yield tuple(a for p in mix.patrons for a in bond_aims(world, p, day))


def _owing(world: World, field: str) -> dict[str, str]:
    """Each counter visit with an outcome whose reply owes `field`'s night work, with the first such outcome."""
    return {v.id: o for v in world.content.visits if v.kind in LET_GO
            for o in [next((o for o, r in v.on_outcome.items() if getattr(r, field) is not None), None)] if o}


def _leaned(aims: tuple[Aim, ...], lean: dict[str, str]) -> tuple[Aim, ...]:
    """`aims` with each visit they leave unserved, or do not name, served by its outcome in `lean` instead."""
    rest = dict(lean)
    out = tuple((b, rest.pop(b) if b in rest and s in UNSERVED else s) for b, s in aims)
    return (*out, *rest.items())


def _routed(route: Route, head: tuple[Aim, ...]) -> tuple[Aim, ...]:
    named = {b for b, _ in head}
    return (*head, *(a for a in route.aims if a[0] not in named))


def candidates(library: Library, beat: str, day: int, when: When) -> Iterator[Candidate]:
    """Each candidate, in search order."""
    world = library.world()
    steer = [c for c in when.conditions if _steerable(c)]
    conds = together(world, [(c, c.states[0]) for c in steer], day)
    leans = [_owing(world, f) for f in OWING]
    wrong = any(r.obliging for r in recorded(when))
    routes = [r for r in load_routes(world) if r.to in _endings(world, when)]
    for route in routes:
        for ahead in ((), conds) if conds else ((),):
            for prefix in _prefixes(world, when, day):
                aims = _routed(route, (*prefix, *ahead))
                yield from (Candidate(aims, refuse, late=route.late, obliging=wrong)
                            for refuse in ((HARMFUL,) if route.harmless else ((), YEARS, HARMFUL)))
                if not route.harmless:
                    yield from (Candidate(_leaned(aims, lean), late=route.late, obliging=wrong) for lean in leans)
    yield from _further(library, when, day, routes, conds, alternatives(library, steer, day))


def _further(library: Library, when: When, day: int, routes: list[Route], conds: tuple[Aim, ...],
             others: list[tuple[Aim, ...]]) -> Iterator[Candidate]:
    """The candidates of the conditions' other ways, a ring left to lapse, a recipe made and a leaning toward one colouring; none when
    the scene has none of these, since the candidates before them already played everything else."""
    world, off, toward, make = library.world(), unrenewed(when), leanings(library, when), to_make(when)
    plain = Leaning({}, ((),))
    if not (others or off or toward or make):
        return
    for leaning in (*toward, plain):
        new = leaning is not plain or bool(off) or bool(make)
        played = load_routes(world) if leaning.every_route else routes
        for route in played:
            for ahead in ((conds,) if new else ()) + tuple(others):
                for prefix in _prefixes(world, when, day):
                    aims = _leaned(_routed(route, (*prefix, *ahead)), leaning.lean) if leaning.lean else \
                        _routed(route, (*prefix, *ahead))
                    for refuse in leaning.refusals:
                        yield Candidate(aims, (*refuse, *(HARMFUL if route.harmless else ())), off, leaning.stays,
                                        route.late, leaning.breaks, make, leaning.obliging)


def _tried(library: Library, part: Part) -> Iterator[Candidate]:
    """The candidates of `part`'s scene: a scene of the close has its own (`closes.py`)."""
    world = library.world()
    closing = next((c for c in closings(world) if c.scene == part.beat), None)
    if closing is None:
        return candidates(library, part.beat, part.day, part.when)
    return close_candidates(library, closing, frozenset(_endings(world, part.when)))


def _came(run: Run, world: World, beat: str) -> bool:
    """`beat` came in `run`; a scene of the close, in its ending played on to the end card (`story/close.py`)."""
    if all(c.scene != beat for c in closings(world)):
        return any(b == beat for b, _ in run.state.results)
    closed = close_of(run.state, world)
    return closed is not None and closed.card and beat in closed.scenes


def search(library: Library, part: Part) -> PartBranch:
    """The branch of one ending beat, or of one part of its candidates (`parts.py`): the first candidate whose run brings
    it, played again checked; otherwise the last candidate's run (with no candidate, one that stops on day 1), unchecked, and
    the beat not come."""
    beat, day, when = part.beat, part.day, part.when
    world, run, wanted = library.world(), None, ",".join(sorted(_endings(library.world(), when))) or "-"
    tried = _tried(library, part)
    if part.count > 1:
        every = list(tried)
        tried = iter(every[part.span(len(every))])
    for candidate in tried:
        run = play(library, SEED, f"ending:{beat}", day + 1, using=candidate_player(world, candidate), checked=False)
        if _came(run, world, beat):
            checked = play(library, SEED, f"ending:{beat}", day + 1, using=candidate_player(world, candidate))
            return PartBranch(beat, wanted, checked, _came(checked, world, beat), "its ending", part.name if part.count > 1 else "")
    run = run or play(library, SEED, f"ending:{beat}", 1, using=candidate_player(world, Candidate(())), checked=False)
    return PartBranch(beat, wanted, run, False, "its ending", part.name if part.count > 1 else "")


def check_ending_scenes(library: Library, jobs: int = 1, only: frozenset[str] | None = None,
                        held_file: Path = HELD_FILE, absent: list[Failure] | None = None,
                        split_file: Path = SPLIT_FILE) -> Scenes:
    """Every ending beat's branch (`only` limits it to those beats), searched across `jobs` processes, judged against
    the held list; with `only`, held lines outside it are not judged stale. With `absent` given, the shard plays only
    the beats, or the parts of a long scene's search (`parts.py`), it owns (`sweep/shard.py`): a part that does not bring
    its beat is no failure here, the scene fails once in `tools/check_sweep_summaries.py` if no part brought it. A held
    line naming no ending beat at all, which every shard sees alike, goes to `absent` for that tool to fail once."""
    steered = load_judged_closes().steered
    every = (*ending_beats(library.world()), *((c.scene, c.day, c.when) for c in closings(library.world()) if c.scene in steered))
    beats = [t for t in every if only is None or t[0] in only]
    held = {b: n for b, n in load_held(held_file).items() if only is None or b in only}
    if absent is None:
        branches = tuple(map_forked(library, search, parted(beats, {}), jobs))
        return Scenes(branches, judged(branches, held, "endings"))
    split = {b: n for b, n in load_split(split_file).items() if b in {t[0] for t in beats}}
    units = parted(beats, split)
    for beat in split:
        grouped(beat, [u.name for u in units if u.beat == beat])
    units = pick(units, mine([(SEED, u.name) for u in units]))
    branches = tuple(map_forked(library, search, units, jobs))
    for b in branches:
        if b.part and not b.came and b.beat not in held and not b.run.failures:
            missed(b.part, b.failures[0].violation.detail)
    named, played = {t[0] for t in every}, {u.beat for u in units}
    absent += judged((), {b: n for b, n in held.items() if b not in named}, "endings")
    settled = tuple(b for b in branches if not b.part or b.came or b.beat in held)
    return Scenes(branches, judged(settled, {b: n for b, n in held.items() if b in played}, "endings"))
