"""Terms branches: for a `when` on a patron's last paid terms, a steered run plays that patron's last visit placed
before the gated beat's day that offers terms (the visit the `when` names as its `job`, when it names one) into owing
the work, and takes a term of the kind aimed at; the diligent player then does the work, which pays it."""

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Command, Next, Serve, State, Terms, Visit, World, asking_terms, counter, terms_offered

from .placed import placed_before

PREFIX = "terms:"
"""An aim's state for a term kind: `"terms:rarity"` plays the visit into owing work and takes a rarity."""
CLOSED = "closed"
"""The kind aimed at to leave an asking with no term taken: the visit is played into owing work, and the asking closed by
going on (`Next`), which records its reply's `"nothing"` term."""
SPARE = "spare"
"""The kind aimed at on the patron's earlier terms jobs when a secret is aimed at: a secret is offered only while
unwritten, so they take nothing if their terms are asked, and are never played into owing work for it."""


def _offering(visit: Visit, kind: str) -> list[str]:
    """The outcomes of `visit` whose reply offers a term of `kind` (any term, for `CLOSED`)."""
    return [o for o, r in visit.on_outcome.items() if any(kind == CLOSED or t.kind == kind for t in r.terms)]


def terms_aims(world: World, patron: str, kind: str, day: int, job: str | None = None) -> tuple[tuple[str, str], ...]:
    """The aim on `patron`'s last visit placed before `day` that offers terms (on `job`, when given and placed before
    `day`), when it offers `kind`; for a secret, also the `SPARE` aims on the patron's earlier terms jobs."""
    jobs = [v for v in placed_before(world, patron, day - 1) if any(r.terms for r in v.on_outcome.values())]
    if job is not None:
        jobs = jobs[:next((i + 1 for i, v in enumerate(jobs) if v.id == job), 0)]
    if not jobs or not _offering(jobs[-1], kind):
        return ()
    spare = tuple((v.id, PREFIX + SPARE) for v in jobs[:-1]) if kind == "secret" else ()
    return ((jobs[-1].id, PREFIX + kind), *spare)


def toward_terms(state: State, library: Library, world: World, visit: Visit, kind: str) -> Command | None:
    """Take a term of `kind` while `visit` asks terms (close the asking, for `CLOSED`); else, at the counter, promise the
    work a reply offering one."""
    entry = asking_terms(state, visit.id)
    if kind == CLOSED and entry is not None:
        return Next()
    if kind == SPARE:
        return None if entry is None else next(Terms(visit.id, t.id) for t in terms_offered(state, world, entry)
                                               if t.kind == "nothing")
    if entry is not None:
        return next((Terms(visit.id, t.id) for t in terms_offered(state, world, entry) if t.kind == kind), None)
    if counter(state, world) != visit.id or any(o.visit == visit.id for o in state.ledger):
        return None
    outcomes = _offering(visit, kind)
    if visit.kind == "ask":
        return next((Choose(visit.id, p.outcome) for p in visit.picks if p.outcome in outcomes), None)
    case = library.cases[visit.case or ""]
    return next((Serve(visit.id, c, r) for c, remedies in case.treats.items() for r in remedies
                 if case.remedy(r).outcome in outcomes), None)
