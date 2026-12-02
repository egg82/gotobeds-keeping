"""Terms branches: for a `when` on a patron's last paid terms, a steered run plays that patron's last visit placed
before the gated beat's day that offers terms into owing the work, and takes a term of the kind aimed at; the diligent
player then does the work, which pays it."""

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Command, Next, Serve, State, Terms, Visit, World, asking_terms, counter, terms_offered

from .placed import placed_before

PREFIX = "terms:"
"""An aim's state for a term kind: `"terms:rarity"` plays the visit into owing work and takes a rarity."""
SPARE = "spare"
"""The kind aimed at on the patron's earlier terms jobs when a secret is aimed at: a secret is offered only while
unwritten, so they take nothing if their terms are asked, and are never played into owing work for it."""
CLOSED = "closed"
"""The kind aimed at when the asking is closed untaken (`Next`): promises work a reply offering terms, then leaves
the counter."""


def _offering(visit: Visit, kind: str) -> list[str]:
    """The outcomes of `visit` whose reply offers a term of `kind`, or any term when `kind` is `CLOSED`."""
    return [o for o, r in visit.on_outcome.items()
            if (bool(r.terms) if kind == CLOSED else any(t.kind == kind for t in r.terms))]


def terms_aims(world: World, patron: str, kind: str, day: int) -> tuple[tuple[str, str], ...]:
    """The aim on `patron`'s last visit placed before `day` that offers terms, when it offers `kind`; for a secret, also
    the `SPARE` aims on the patron's earlier terms jobs."""
    jobs = [v for v in placed_before(world, patron, day - 1) if any(r.terms for r in v.on_outcome.values())]
    if not jobs or not _offering(jobs[-1], kind):
        return ()
    spare = tuple((v.id, PREFIX + SPARE) for v in jobs[:-1]) if kind == "secret" else ()
    return ((jobs[-1].id, PREFIX + kind), *spare)


def toward_terms(state: State, library: Library, world: World, visit: Visit, kind: str) -> Command | None:
    """Take a term of `kind` while `visit` asks terms (or `Next` when `kind` is `CLOSED`); else, at the counter,
    promise the work a reply offering one."""
    entry = asking_terms(state, visit.id)
    if kind == SPARE:
        return None if entry is None else next(Terms(visit.id, t.id) for t in terms_offered(state, world, entry)
                                               if t.kind == "nothing")
    if entry is not None:
        if kind == CLOSED:
            return Next()
        return next((Terms(visit.id, t.id) for t in terms_offered(state, world, entry) if t.kind == kind), None)
    if counter(state, world) != visit.id or any(o.visit == visit.id for o in state.ledger):
        return None
    outcomes = _offering(visit, kind)
    if visit.kind == "ask":
        return next((Choose(visit.id, p.outcome) for p in visit.picks if p.outcome in outcomes), None)
    case = library.cases[visit.case or ""]
    return next((Serve(visit.id, c, r) for c, remedies in case.treats.items() for r in remedies
                 if case.remedy(r).outcome in outcomes), None)
