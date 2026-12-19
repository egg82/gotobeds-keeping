"""Every visit in content comes, and every case it carries is taken on, in at least one steered run of the sweep (the
branch, term-band and name runs): content nobody can reach fails the build instead of shipping unseen
(docs/decisions/principles.md, "Every visit and case is reached"). The list is the content's own: each visit, its
diagnosis case, and the ring, releasing, calling back or forgetting each of its replies owes, or everyday bottle it
makes up. A visit comes once it has a result or stands on the ledger; a case is taken on once the run serves the visit's
diagnosis, promises the reply's night work or makes up its bottle (`Readout.taken`). An ordinary customer's day is chance by design, so a pool visit with no `when` also comes,
and its case is taken on, when the real draw (`coming`) brings it to any played front-room slot for a seed in
`DRAW_SEEDS`. In the same runs, every customer who comes on a day asking for customers who ask wrong does
(`check_asked`)."""

from collections.abc import Iterable

from gotobeds_app.engine import Visit, World
from gotobeds_app.engine.counter.customers import FRONT, coming, is_customer
from gotobeds_app.engine.counter.draw_away import asks_wrong

from ..run import Failure, Run
from ..violation import Violation

CONTENT_REACHED = "content_reached"
CUSTOMERS_ASK = "customers_ask"
DRAW_SEEDS = range(1, 51)
"""The seeds a pool visit's draw is evaluated over. The draw is a pure function of the seed and the content, so this
reads draws and plays no run; it is fixed here and never widened to make a visit pass (design session on #520)."""


def carried(visit: Visit) -> tuple[str, ...]:
    """The cases `visit` carries, in data order: its diagnosis case, then what each reply owes at night or bottles at the
    counter."""
    owed = (x for r in visit.on_outcome.values() for x in (r.works, r.releases, r.calls, r.forgets, None if r.daylight is None else r.daylight.case) if x is not None)
    return tuple(dict.fromkeys((*((visit.case,) if visit.case else ()), *owed)))


def came(run: Run) -> set[str]:
    """The visits that came in `run`."""
    return {b for b, _ in run.state.results} | {o.visit for o in run.state.ledger}


def drawn(world: World, seeds: Iterable[int] = DRAW_SEEDS) -> frozenset[str]:
    """The pool visits with no `when` that the draw brings to some played day's front-room slot for one of `seeds`."""
    days = [d.day for d in world.content.days.played if d.customers]
    got = {v for seed in seeds for day in days for slot in FRONT for v in coming(world, seed, day, slot)}
    return frozenset(v for v in got if is_customer(world, v) and world.content.visit_by_id[v].when is None)


def check_reached(world: World, runs: Iterable[Run]) -> tuple[Failure, ...]:
    """One failure per visit neither a run nor the pool's draw brought, and per case of a visit that came that no run
    took on (a drawn pool visit's case counts as taken), in content order."""
    seen: set[str] = set(drawn(world))
    taken: set[tuple[str, str]] = {(v, case) for v in seen for case in carried(world.content.visit_by_id[v])}
    for run in runs:
        seen |= came(run)
        taken |= run.readout.taken
    out: list[str] = []
    for v in world.content.visits:
        if v.id not in seen:
            pool = is_customer(world, v.id)
            out.append(f"{v.id} came in no steered run" + (f" and no draw over seeds 1-{DRAW_SEEDS[-1]}" if pool else ""))
            continue
        out += [f"{case} on {v.id} was taken on in no steered run" for case in carried(v) if (v.id, case) not in taken]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)


def check_feast_lines(world: World, runs: Iterable[Run]) -> tuple[Failure, ...]:
    """One failure per news candidate a villager tags `feast` that no run of `runs` said (`State.said` holds it), in content
    order: a feast line nobody can hear is wasted data (docs/decisions/principles.md, "Every visit and case is reached"). The
    runs are the sweep's steered and paced ones, which play the year's customers; a feast with no reach is reported, never
    given a wider window."""
    said = {line for run in runs for _, line, _ in run.state.said}
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, f"{line}, {p.id}'s feast line, was said in no run"), ())
                 for p in world.content.villagers for n in p.news if n.tag == "feast" and (line := n.line) not in said)


def check_asked(world: World, runs: Iterable[Run]) -> tuple[int, tuple[Failure, ...]]:
    """How many customers came on a played day whose `customers_ask` is `"wrong"` across `runs`, and one failure per
    customer among them who asks for the right remedy (`asks_wrong`), so the day's lesson that the ask isn't the need
    holds for whoever comes."""
    days = {d.day for d in world.content.days.played if d.customers_ask == "wrong"}
    came = [(r, day, v) for r in runs for day, vs in r.readout.came_on.items() if day in days for v in vs]
    out = [Failure(r.seed, r.player, Violation(CUSTOMERS_ASK, f"day {day}: {v} asks for the right remedy"), ())
           for r, day, v in came if not asks_wrong(world.content.visit_by_id[v])]
    return len(came), tuple(out)
