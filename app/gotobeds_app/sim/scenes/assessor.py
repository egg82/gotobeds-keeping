"""Cobb's ladder is reachable (docs/decisions/marsh.md, "The Assessor reads the chalk"): each stage's scene comes in a
run of the work-hard-write-nothing schedule (`workings.py`), with the choices of a policy that names the stage taken
ahead of it, paced to bring Cobb to that stage on one of his visits, played to past the day that tells it (the
visit's own: its morning when that is played, else its afternoon); and Wat's warning comes in such a run, steered into its own
`when` too, paced to bring the stage he warns of to a visit with a played day before it, the morning it rides on. Each
target tries those visits earliest first, plays unchecked until one brings its scene, then plays that one again with every invariant
checked. A scene no visit brings fails, unless `assessor_held.json` holds it (`held.py`)."""

from dataclasses import dataclass
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.engine import World, eve_of, when_of

from ..run import Failure, Run, play
from ..branches.check import Branch, together
from .held import judged, load_held
from ..branches.pool import Forked
from ..branches.steer import Aim
from .workings import paced, working_aims
from ..policies.load import load_policies
from ..sweep.shard import mine, pick

HELD_FILE = Path(__file__).with_name("assessor_held.json")
SEED = 1
WARNING = "warning"
"""The `state` of the warning's branch; a stage's branch carries the stage's id."""


@dataclass(frozen=True)
class Target:
    scene: str
    stage: str
    """The stage whose scene it is, or `WARNING`."""
    level: int
    """The step of the ladder Cobb must stand on at the visit."""
    visits: tuple[tuple[int, int], ...]
    """Cobb's visits to pace toward, earliest first, each with the day a run toward it plays to: past the day that
    tells it, or up to the visit's own day for the warning."""
    ahead: tuple[Aim, ...] = ()
    """Aims taken ahead of the schedule's: the warning's own `when`, or the choices of the policy in `policies.json`
    that names the stage."""


@dataclass(frozen=True)
class Climbed:
    branches: tuple[Branch, ...]
    failures: tuple[Failure, ...]
    """Each run's broken invariants, each branch that did not come and is not held, and each stale held line."""


def cobb_visits(world: World) -> tuple[int, ...]:
    """Cobb's visits up to the ending day."""
    law, played = world.content.assessor, {d.day for d in world.content.days.played}
    end = world.content.endings.day if world.content.endings is not None else max(played, default=0)
    out, day = list[int](), 0
    while law is not None and (day := world.calendar.next_start(day, law.visits_on) or end + 1) <= end:
        out.append(day)
    return tuple(out)


def targets(world: World) -> tuple[Target, ...]:
    """A target per stage on each of Cobb's visits, then Wat's warning at the stage he
    warns of on his visits that follow a played day within a week."""
    law = world.content.assessor
    if law is None:
        return ()
    played = sorted(d.day for d in world.content.days.played)
    told = tuple((v, v + 1) for v in cobb_visits(world))
    chosen = {p.stage: p.chooses for p in load_policies() if p.stage is not None}
    out = [Target(s.scene, s.id, s.level, told, chosen.get(s.id, ())) for s in law.stages]
    if law.warning is not None:
        when = when_of(world, law.warning)
        eves = tuple((v, v) for v in cobb_visits(world) if any(eve_of(world, d, v) for d in played))
        last = max((max(d for d in played if d < v) for v, _ in eves), default=1)
        ahead = together(world, [(c, c.states[0]) for c in when.conditions], last) if when else ()
        out.append(Target(law.warning, WARNING, law.warning_from, eves, ahead))
    return tuple(out)


def _came(run: Run, scene: str) -> bool:
    return any(b == scene for b, _ in run.state.results)


Toward = tuple[Target, int, bool]
"""The run toward a target's visit, by its index in `Target.visits`, checked or not."""


def toward(library: Library, run: Toward) -> Run:
    """The run toward a target's visit, paced up the ladder from its aims taken ahead of the schedule's."""
    target, i, checked = run
    world, (visit, day) = library.world(), target.visits[i]
    aims = (*target.ahead, *((v, s) for v, s in working_aims(world).items() if v not in dict(target.ahead)))
    return play(library, SEED, f"assessor:{target.stage}:{visit}", day, using=paced(aims, target.level, visit), checked=checked)


def _climbed(library: Library, pool: Forked, found: list[Target], width: int) -> list[Branch]:
    """Each target's branch: its scene brought by the first of Cobb's visits a paced run brings it on, that run played
    again checked; otherwise the last visit's run, unchecked, and the scene not come. The visits are tried earliest
    first, `width` of each target still searching at a time, every target's in one round; a run past the first that
    brings the scene is played and set aside, so the branches are the ones a search one visit at a time finds."""
    tried, came, last = [0] * len(found), dict[int, int](), dict[int, Run]()
    while searching := [k for k, t in enumerate(found) if k not in came and tried[k] < len(t.visits)]:
        batch = [(k, i) for k in searching for i in range(tried[k], min(tried[k] + width, len(found[k].visits)))]
        for (k, i), run in zip(batch, pool.map(toward, [(found[k], i, False) for k, i in batch]), strict=True):
            if k in came:
                continue
            if _came(run, found[k].scene):
                came[k] = i
            else:
                last[k] = run
        for k in searching:
            tried[k] += width
    checked = dict(zip(came, pool.map(toward, [(found[k], i, True) for k, i in came.items()]), strict=True))
    out: list[Branch] = []
    for k, t in enumerate(found):
        run = checked.get(k) or last.get(k) or play(library, SEED, f"assessor:{t.stage}", 1, checked=False)
        out.append(Branch(t.scene, t.stage, run, k in checked and _came(run, t.scene), "Cobb's ladder at"))
    return out


def climb(library: Library, target: Target) -> Branch:
    """The branch of `target` (`_climbed`), played in this process."""
    return _climbed(library, Forked(library), [target], 1)[0]


def check_assessor(library: Library, jobs: int = 1, held_file: Path = HELD_FILE) -> Climbed:
    """Every target's branch, played across `jobs` processes, judged against the held list; a sharded sweep plays the
    targets its shard owns (`sweep/shard.py`), and holds the others' scenes aside."""
    found = targets(library.world())
    own = pick(found, mine([(SEED, f"assessor:{t.stage}") for t in found]))
    with Forked(library, jobs) as pool:
        branches = tuple(_climbed(library, pool, list(own), max(jobs, 1)))
    others = {t.scene for t in found} - {t.scene for t in own}
    return Climbed(branches, judged(branches, {b: n for b, n in load_held(held_file).items() if b not in others}, "assessor"))
