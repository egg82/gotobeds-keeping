"""Every visit in content comes, and every case it carries is taken on, in at least one steered run of the sweep (the
branch, term-band and name runs): content nobody can reach fails the build instead of shipping unseen (docs/decisions.md,
"Every visit and case is reached"). The list is the content's own: each visit, its diagnosis case, and the ring,
releasing, calling back or forgetting each of its replies owes. A visit comes once it has a result or stands on the
ledger; a case is taken on once the run serves the visit's diagnosis or promises the reply's night work
(`Readout.taken`)."""

from collections.abc import Iterable

from gotobeds_app.engine import Visit, World

from ..run import Failure, Run
from ..violation import Violation

CONTENT_REACHED = "content_reached"


def carried(visit: Visit) -> tuple[str, ...]:
    """The cases `visit` carries, in data order: its diagnosis case, then what each reply owes at night."""
    owed = (x for r in visit.on_outcome.values() for x in (r.works, r.releases, r.calls, r.forgets) if x is not None)
    return tuple(dict.fromkeys((*((visit.case,) if visit.case else ()), *owed)))


def came(run: Run) -> set[str]:
    """The visits that came in `run`."""
    return {b for b, _ in run.state.results} | {o.visit for o in run.state.ledger}


def check_reached(world: World, runs: Iterable[Run]) -> tuple[Failure, ...]:
    """One failure per visit no run brought and per case of a visit that came that no run took on, in content order."""
    seen: set[str] = set()
    taken: set[tuple[str, str]] = set()
    for run in runs:
        seen |= came(run)
        taken |= run.readout.taken
    out: list[str] = []
    for v in world.content.visits:
        if v.id not in seen:
            out.append(f"{v.id} came in no steered run")
            continue
        out += [f"{case} on {v.id} was taken on in no steered run" for case in carried(v) if (v.id, case) not in taken]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)
