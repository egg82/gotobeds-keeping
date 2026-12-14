"""Terms: what the shopkeeper asks a patron in return for night work (the design doc, "Trade: terms, not haggling";
docs/decisions/trade.md, "Patrons pay on terms"). A short story choice, never haggling: a rarity, a secret, or nothing.

When a serve or an ask pick promises night work whose reply has `terms`, the commission is owed with `asking` set. A
visit promised at the counter stays there while its terms are asked (`visits.py`). The asking closes when a term is
taken (`Terms`, `ask.py`), or as `"nothing"` when the visit leaves the counter untaken or the slot ends with it still
open. Either way the term goes on `State.terms`, never removed. It is paid when the work concludes (`pay`, from
`back_room/night.py` and `back_room/release.py`), and a job that lapses pays nothing. A rarity's `brings` go into stock.
A secret is a grimoire entry keyed `{"paid": term id}`, written once the term is paid (`standing/known.py`).

`offered` is what may be taken now: every term of the reply, a secret only while its entry is unwritten
(docs/decisions/principles.md, "Every option works as worded, and none is offered twice"), and a term carrying `trust`
only while the patron's trust stands in one of those bands, so a wary patron drives a harder bargain. The term taken is
recorded by id, so what it showed is what is paid, wherever trust goes before the work is done. `last_kind` is what a
`when` on `terms` reads: the kind of the last terms a patron paid on, so a line keyed on it can say what was handed
over; with a `job` named, `job_kind` reads that one visit's instead, for a line about that job."""

from ..content import Paid, Term
from ..content.kinds.terms_data import TERM_KINDS
from ..standing.patrons import band
from ..state import Open, State, replace
from ..stock import put
from ..world import World

__all__ = ["TERM_KINDS", "asking", "close", "job_kind", "last_kind", "offered", "paid", "pay", "take", "taken", "terms_for"]


def terms_for(world: World, entry: Open) -> tuple[Term, ...]:
    """The terms the reply `entry` owes work for offers; empty when it offers none."""
    visit = next((v for v in world.content.visits if v.id == entry.visit), None)
    reply = None if visit is None or entry.outcome is None else visit.on_outcome.get(entry.outcome)
    return () if reply is None else reply.terms


def secret_entry(world: World, term: str) -> str | None:
    """The grimoire entry a secret term writes once paid, or None."""
    return next((e.id for e in world.content.grimoire.entries if isinstance(e.learned, Paid) and e.learned.term == term),
                None)


def offered(state: State, world: World, entry: Open) -> tuple[Term, ...]:
    """The terms `entry` may take now, in data order: none unless its terms are being asked."""
    if not entry.asking:
        return ()
    written = {x for x, _ in state.learned}
    patron = next((v.villager for v in world.content.visits if v.id == entry.visit), "")
    return tuple(t for t in terms_for(world, entry) if (t.kind != "secret" or secret_entry(world, t.id) not in written)
                 and (not t.trust or band(state, patron) in t.trust))


def asking(state: State, visit: str) -> Open | None:
    return next((o for o in state.ledger if o.visit == visit and o.asking), None)


def take(state: State, entry: Open, term: str) -> State:
    """`state` with the asking for `entry` closed on `term`."""
    done = replace(entry, asking=False)
    return replace(state, ledger=tuple(done if o is entry else o for o in state.ledger),
                   terms=(*state.terms, (entry.visit, term)))


def close(state: State, world: World, visit: str | None = None) -> State:
    """`state` with every asking still open (only `visit`'s, when given) closed on its `"nothing"` term."""
    for entry in [o for o in state.ledger if o.asking and visit in (None, o.visit)]:
        nothing = next(t.id for t in terms_for(world, entry) if t.kind == "nothing")
        state = take(state, next(o for o in state.ledger if o.visit == entry.visit), nothing)
    return state


def taken(state: State, world: World, visit: str) -> Term | None:
    """The term `visit`'s job closed on, or None."""
    term = next((t for v, t in state.terms if v == visit), None)
    found = (t for v in world.content.visits if v.id == visit for r in v.on_outcome.values() for t in r.terms)
    return next((t for t in found if t.id == term), None)


def pay(state: State, world: World, entry: Open) -> State:
    """`state` once `entry`'s work concludes: a rarity taken goes into stock (a secret is written by its entry)."""
    term = taken(state, world, entry.visit)
    return put(state, term.brings) if term is not None and term.kind == "rarity" else state


def _concluded(state: State, visit: str) -> bool:
    """`visit`'s work is done: it is off the ledger with a result other than a lapse."""
    if any(o.visit == visit for o in state.ledger):
        return False
    return next((r for b, r in reversed(state.results) if b == visit), "none") != "none"


def paid(state: State, term: str) -> bool:
    """`term` was taken for a job whose work has concluded, so it has been paid."""
    return any(t == term and _concluded(state, v) for v, t in state.terms)


def job_kind(state: State, world: World, visit: str) -> str:
    """The kind of the terms `visit`'s job was paid on; `""` when it has not concluded or closed on none."""
    term = taken(state, world, visit) if _concluded(state, visit) else None
    return "" if term is None else term.kind


def last_kind(state: State, world: World, patron: str) -> str:
    """The kind of the last terms `patron` paid on (a lapsed job paid nothing); `""` when they have paid none."""
    villager = {v.id: v.villager for v in world.content.visits}
    last = next((v for v, _ in reversed(state.terms) if villager.get(v) == patron and _concluded(state, v)), None)
    return "" if last is None else job_kind(state, world, last)
