"""Ebba's pace keeps its target (docs/decisions.md, "Ebba comes up the causeway with the forbidden work"): the policies
that mark `ebba` in `policies.json` are played to the ending's day, and the one that says yes to every patron leaves her
at the back step while one patron's way leaves her partway up the causeway, post 6 to post 2. A content change that
moves either fails here, and `WORKINGS_TO_POST` is retuned. Her post is read off the workings, which an ending fixing
does not move."""

from gotobeds_app.content import Library
from gotobeds_app.engine import BACK_STEP, FAR_POST, World, post_on
from gotobeds_app.engine.marsh.posts import STAYS_AWAY

from ..policies import Policy, load_policies, variants
from ..policies.runs import ending_day, policy_player
from ..run import Failure, Run, play
from ..violation import EBBA_PACE, Violation

SEED = 1
PARTWAY = range(BACK_STEP + 2, FAR_POST)
"""Post 2 to post 6: nearer than the far post, short of the last stretch."""


def counted(run: Run) -> int:
    """The workings that bring her nearer."""
    return sum(1 for _, kind in run.state.workings if kind not in STAYS_AWAY)


def pace_failures(library: Library, policies: tuple[Policy, ...] | None = None,
                  until: int | None = None) -> tuple[tuple[Run, ...], tuple[Failure, ...]]:
    """The runs of every policy that names where it leaves her (`policies`, default all on file), played to `until`
    (default the day after the ending's), with a failure for each that leaves her elsewhere and for each place no policy
    names."""
    world, runs, failures = library.world(), list[Run](), list[Failure]()
    marked = [p for p in (load_policies() if policies is None else policies) if p.ebba is not None]
    for place in ("back_step", "partway"):
        if not any(p.ebba == place for p in marked):
            failures.append(Failure(0, "pace", Violation(EBBA_PACE, f"no policy leaves her {place}"), ()))
    for policy in marked:
        for aim in variants(world, policy):
            run = _play(library, world, policy, aim, until)
            post = post_on(run.state, run.state.day)
            runs.append(run)
            failures += run.failures
            if post != BACK_STEP if policy.ebba == "back_step" else post not in PARTWAY:
                detail = f"{run.player} left her at post {post} with {counted(run)} workings, not {policy.ebba}"
                failures.append(Failure(run.seed, run.player, Violation(EBBA_PACE, detail), run.log))
    return tuple(runs), tuple(failures)


def _play(library: Library, world: World, policy: Policy, aim: str | None, until: int | None) -> Run:
    name = policy.name if aim is None else f"{policy.name}:{aim}"
    day = ending_day(world) if until is None else until
    return play(library, SEED, name, day, using=policy_player(world, policy, aim, SEED), checked=False)
