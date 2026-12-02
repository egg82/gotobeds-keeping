"""Terms keyed on trust: for each term with `trust` and each band it names, a steered run plays the patron's earlier
visits so their trust lands in that band (`trust.py`), then plays a placed visit offering the term into owing its work
and takes a term of that kind (`terms.py`). The patron must stand in the band as the visit comes, and the term taken
must be this one, at one such visit at least, tried in day order: the band can be reached where the term is offered,
and the term written before it in the reply is not offered in its place. One term may be offered on several visits, and a band out of reach on one of them (close on a patron's
first visit) is reached on a later one."""

from gotobeds_app.content import Library
from gotobeds_app.engine import Term, Visit, World, band as band_of

from ..run import play
from .check import SEED, Branch, stood
from .placed import placed_days
from .steer import steered
from .terms import PREFIX
from .trust import trust_aims


def _offering(world: World, days: dict[str, int]) -> dict[str, tuple[Term, list[Visit]]]:
    """Each term with `trust`, by id, and the placed visits offering it, in day order."""
    out: dict[str, tuple[Term, list[Visit]]] = {}
    for v in sorted((v for v in world.content.visits if v.id in days), key=lambda v: days[v.id]):
        for t in {t.id: t for r in v.on_outcome.values() for t in r.terms if t.trust}.values():
            out.setdefault(t.id, (t, []))[1].append(v)
    return out


def _branch(library: Library, world: World, term: Term, visit: Visit, band: str, day: int,
            checked: bool) -> Branch:
    aims = (*trust_aims(world, visit.villager, band, day - 1), (visit.id, PREFIX + term.kind))
    run = play(library, SEED, f"term:{term.id}:{band}", day + 1, using=steered(aims), checked=checked)
    held = band in stood(world, run, visit.id, lambda s: band_of(s, visit.villager))
    taken = held and (visit.id, term.id) in run.state.terms
    return Branch(f"{term.id} on {visit.id}", band, run, taken, f"{visit.villager}'s trust")


def check_term_bands(library: Library, world: World, only: frozenset[str] | None = None,
                     states: frozenset[str] | None = None, at: frozenset[str] | None = None,
                     checked: bool = True) -> list[Branch]:
    """One branch per term with `trust` and band it names: the first visit offering it where the run takes it, else
    the last one tried. `only` limits it to those terms, `states` to those bands, `at` to those visits; `checked` is
    `play`'s."""
    days = placed_days(world)
    out: list[Branch] = []
    for term, visits in _offering(world, days).values():
        if only is not None and term.id not in only:
            continue
        for band in (b for b in term.trust if states is None or b in states):
            tried = (_branch(library, world, term, visit, band, days[visit.id], checked) for visit in visits if at is None or visit.id in at)
            found: Branch | None = None
            for found in tried:
                if found.came and not found.failures:
                    break
            if found is not None:
                out.append(found)
    return out
