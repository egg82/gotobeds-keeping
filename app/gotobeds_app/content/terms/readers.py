"""Every term a job offers has a reader (docs/decisions/trade.md, "Patrons pay on terms": a choice nothing reacts to
doesn't ship). A reader of a kind is a scene with a `when` on that patron's last terms naming the kind, placed after the
job is settled (its played day plus `due_in_days`) and no later than the day of the patron's next job offering terms, so
the last terms it reads are this job's. A patron's last terms are the last job that paid, so after the patron's first
terms job the reader's `when` must also name the job's own beat; else it would answer an earlier job's terms when this
one lapsed. A scene whose `when` names the job itself (`job`) reads that job's terms wherever it is placed after it is
settled. A job with no visit of its patron placed after it is the patron's last, and the endings read its terms."""

from collections.abc import Iterator

from ...engine import Content, Scene, Visit, read_when
from ..problem import Problem
from ..when_checks import last_open, placed_days


def check_term_readers(content: Content) -> tuple[Problem, ...]:
    """`term_without_reader` at `visits[i]` for a placed job with a kind of term no reader answers, `detail` the
    kind."""
    return tuple(_readers(content))


def _kinds(visit: Visit) -> list[str]:
    return list(dict.fromkeys(t.kind for r in visit.on_outcome.values() for t in r.terms))


def _reads(content: Content, scene: Scene, patron: str, kind: str, beat: str | None) -> bool:
    """`scene` keys on `patron`'s last terms being `kind`, and on `beat` too when one is given."""
    found = when.conditions if (when := read_when(content, scene)) is not None else ()
    return (any(c.terms == patron and c.job is None and kind in c.states for c in found)
            and (beat is None or any(c.beat == beat for c in found)))


def _names(content: Content, scene: Scene, job: Visit, kind: str) -> bool:
    """`scene` keys on the terms `job` itself was paid on being `kind`."""
    found = when.conditions if (when := read_when(content, scene)) is not None else ()
    return any(c.terms == job.villager and c.job == job.id and kind in c.states for c in found)


def _readers(content: Content) -> Iterator[Problem]:
    days = placed_days(content)
    jobs = [v for v in content.visits if v.id in days and _kinds(v)]
    for i, v in enumerate(content.visits):
        if v not in jobs:
            continue
        settled = last_open(content, v.id, days[v.id])
        if not any(u.villager == v.villager and days.get(u.id, 0) > settled for u in content.visits):
            continue
        others = [days[j.id] for j in jobs if j.villager == v.villager and j is not v]
        until = min((d for d in others if d > days[v.id]), default=None)
        beat = v.id if any(d < days[v.id] for d in others) else None
        for kind in _kinds(v):
            if not any(settled < days.get(s.id, 0) and (_names(content, s, v, kind) or _reads(content, s, v.villager, kind, beat)
                                                         and days[s.id] <= (until or days[s.id]))
                       for s in content.scenes):
                yield Problem(f"visits[{i}]", "term_without_reader", (kind,))
