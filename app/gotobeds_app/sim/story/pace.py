"""Ebba's pace keeps its target (docs/decisions/marsh.md, "Ebba comes up the causeway with the forbidden work"): the
policies that mark `ebba` in `policies.json` are played to the ending's day, and the one that says yes to every patron
leaves her at the back step, with her line there played (`Figure.at_step`), while one patron's way leaves her partway up
the causeway, post 6 to post 1, never the back step. A content change that moves either fails here, and
`WORKINGS_TO_POST` is retuned. Her post is read off the workings, which an ending fixing does not move.

The scenes that wait on the back step (`step_scenes`) must come in some run that reaches it, over the seeds the yes
policy is played with, unless `pace_held.json` holds them under an issue (`scenes/held.py`). A route that names a `scene`
(the front-door signs only a particular way of playing reaches) must bring that scene itself. So must each scene that
waits on the years spent (`years_scenes`): the regulars' remarks on the shopkeeper's looks."""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.engine import BACK_STEP, FAR_POST, World, close_scenes, post_on, read_of, read_when
from gotobeds_app.engine.marsh.posts import STAYS_AWAY

from ..policies import Policy, load_policies, variants
from ..policies.runs import ending_day, policy_player
from ..branches.check import Branch
from ..branches.pool import map_forked
from ..run import Failure, Run, play
from ..scenes.held import held_failures, judged, load_held
from ..sweep.shard import mine, pick
from ..violation import BRANCH_REACHABLE, EBBA_PACE, Violation

HELD_FILE = Path(__file__).with_name("pace_held.json")
SEED = 1
BACK_STEP_SEEDS = 6
"""Seeds 1 to this each marked policy is played with: Hob's front-door sign comes only on some of the yes policy's."""
PARTWAY = range(BACK_STEP + 1, FAR_POST)
"""Post 1 to post 6: nearer than the far post, short of the back step."""


def counted(run: Run) -> int:
    """The workings that bring her nearer."""
    return sum(1 for _, kind in run.state.workings if kind not in STAYS_AWAY)


def step_scenes(world: World) -> tuple[str, ...]:
    """The scenes that wait on Ebba standing at the back step: her own line there, and each riding scene whose `when`
    names the step, as the hold's `post` or as the report of post 0."""
    figure = world.content.figure
    found = [] if figure is None else [figure.at_step]
    for riding in world.content.days.riding:
        when = read_of(world, riding.scene)
        if when is not None and any(c.hold == "post" and "step" in c.states or c.hold == "report" and str(BACK_STEP) in c.states
                                    for c in when.conditions):
            found.append(riding.scene)
    return tuple(found)


def years_scenes(world: World) -> tuple[str, ...]:
    """The scenes whose `when` reads the years spent, riding or not, in content order; not an ending's close, which reads
    them after the ending and is counted by the close's own readout."""
    closing = close_scenes(world.content)
    return tuple(s.id for s in world.content.scenes if (w := read_when(world.content, s)) is not None and w.on_years and s.id not in closing)


def unmet(scenes: Sequence[str], came: set[str], state: str, wanted: str) -> list[Failure]:
    """A failure for each of `scenes` not in `came`, worded as `Branch` words a scene that did not come."""
    return [Failure(0, "pace", Violation(BRANCH_REACHABLE, f"{s} did not come with {wanted} {state}"), ()) for s in scenes if s not in came]


def years_failures(world: World, runs: tuple[Run, ...], absent: list[Failure] | None = None) -> tuple[Failure, ...]:
    """A failure for each scene that waits on the years (`years_scenes`) that came in none of `runs`: one that rides in
    no day's `days.riding`, or whose band no run reaches before its regular's visit. Nothing is held. With `absent` given,
    `runs` are one shard's share, so the scenes that came in none of them go there for `tools/check_sweep_summaries.py`."""
    if absent is not None:
        absent += unmet(years_scenes(world), {b for r in runs for b, _ in r.state.results}, "in its band", "the years spent")
        return ()
    if not runs:
        return ()
    came = {b for r in runs for b, _ in r.state.results}
    bare = replace(runs[0], failures=())
    branches = tuple(Branch(s, "in its band", bare, s in came, "the years spent") for s in years_scenes(world))
    return judged(branches, {}, "pace")


def pace_failures(library: Library, policies: tuple[Policy, ...] | None = None, until: int | None = None,
                  seeds: int = BACK_STEP_SEEDS, jobs: int = 1) -> tuple[tuple[Run, ...], tuple[Failure, ...]]:
    """The runs of every policy that names where it leaves her (`policies`, default all on file), played to `until`
    (default the day after the ending's), each with seeds 1 to `seeds`, across `jobs` processes (`branches/pool.py`), those
    the active shard owns (`sweep/shard.py`); a failure for each that leaves her elsewhere, for each back-step run where her line there never played,
    and for each place no policy names."""
    world, runs, failures = library.world(), list[Run](), list[Failure]()
    marked = [p for p in (load_policies() if policies is None else policies) if p.ebba is not None]
    for place in ("back_step", "partway"):
        if not any(p.ebba == place for p in marked):
            failures.append(Failure(0, "pace", Violation(EBBA_PACE, f"no policy leaves her {place}"), ()))
    line = None if world.content.figure is None else world.content.figure.at_step
    plays = [(policy, aim, until, seed) for policy in marked for aim in variants(world, policy)
             for seed in range(SEED, min(seeds, policy.seeds or seeds) + 1)]
    plays = pick(plays, mine([(seed, f"pace:{policy.name}:{aim}") for policy, aim, _, seed in plays]))
    for (policy, _, _, seed), run in zip(plays, map_forked(library, _played, plays, jobs)):
        post = post_on(run.state, run.state.day)
        runs.append(run)
        failures += run.failures
        wrong = f"left her at post {post} with {counted(run)} workings, not {policy.ebba}"
        if post != BACK_STEP if policy.ebba == "back_step" else post not in PARTWAY:
            failures.append(Failure(seed, run.player, Violation(EBBA_PACE, f"{run.player} {wrong}"), run.log))
        elif policy.ebba == "back_step" and line is not None and all(b != line for b, _ in run.state.results):
            detail = f"{run.player} reached the back step and {line} never played"
            failures.append(Failure(seed, run.player, Violation(EBBA_PACE, detail), run.log))
        elif policy.scene is not None and all(b != policy.scene for b, _ in run.state.results):
            detail = f"{run.player} reached the back step and {policy.scene} never came"
            failures.append(Failure(seed, run.player, Violation(EBBA_PACE, detail), run.log))
    return tuple(runs), tuple(failures)


def step_failures(world: World, runs: tuple[Run, ...], held: dict[str, int] | None = None,
                  absent: list[Failure] | None = None) -> tuple[Failure, ...]:
    """A failure for each scene that waits on the back step (`step_scenes`) that came in none of the `runs` that reached
    it and is not held (`pace_held.json`), and for each held scene that came or is not one of them. With `absent` given,
    `runs` are one shard's share: the scenes that came in none of them and are not held go there for
    `tools/check_sweep_summaries.py`, and the held ones that came or are no such scene stay failures."""
    if absent is not None:
        held = load_held(HELD_FILE) if held is None else held
        scenes = step_scenes(world)
        came = {b for r in runs if post_on(r.state, r.state.day) == BACK_STEP for b, _ in r.state.results}
        absent += unmet([s for s in scenes if s not in held], came, "the back step", "Ebba at")
        return held_failures({s: s in came for s in scenes}, held, "pace")
    reached = [r for r in runs if post_on(r.state, r.state.day) == BACK_STEP]
    if not reached:
        return ()
    came = {b for r in reached for b, _ in r.state.results}
    bare = replace(reached[0], failures=())
    branches = tuple(Branch(s, "the back step", bare, s in came, "Ebba at") for s in step_scenes(world))
    return judged(branches, load_held(HELD_FILE) if held is None else held, "pace")


def _played(library: Library, job: tuple[Policy, str | None, int | None, int]) -> Run:
    policy, aim, until, seed = job
    world = library.world()
    name = policy.name if aim is None else f"{policy.name}:{aim}"
    day = ending_day(world) if until is None else until
    return play(library, seed, name, day, using=policy_player(world, policy, aim, seed), checked=False)
