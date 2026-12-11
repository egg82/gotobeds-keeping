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
from ..sweep.shard import mine, pick
from .pool import map_forked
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


Band = tuple[str, str, tuple[tuple[str, int], ...], bool]
"""A term's id, a band it names, the ids of the visits offering it to try in turn with each one's day, and whether runs
are checked: ids, since content does not pickle."""


def _first_taken(library: Library, job: Band) -> Branch | None:
    """The branch of the first visit where the run takes the term, else of the last one tried; None with none to try."""
    term_id, band, visits, checked = job
    world, found = library.world(), None
    term = _offering(world, placed_days(world))[term_id][0]
    for visit, day in visits:
        found = _branch(library, world, term, world.content.visit_by_id[visit], band, day, checked)
        if found.came and not found.failures:
            break
    return found


def check_term_bands(library: Library, world: World, only: frozenset[str] | None = None,
                     states: frozenset[str] | None = None, at: frozenset[str] | None = None,
                     checked: bool = True, jobs: int = 1) -> list[Branch]:
    """One branch per term with `trust` and band it names (`_first_taken`), across `jobs` processes (`pool.py`).
    `only` limits it to those terms, `states` to those bands, `at` to those visits; `checked` is `play`'s."""
    days = placed_days(world)
    bands: list[Band] = [(term.id, band, tuple((v.id, days[v.id]) for v in visits if at is None or v.id in at), checked)
                         for term, visits in _offering(world, days).values() if only is None or term.id in only
                         for band in term.trust if states is None or band in states]
    bands = pick(bands, mine([(SEED, f"term:{b[0]}:{b[1]}") for b in bands]))
    return [b for b in map_forked(library, _first_taken, bands, jobs) if b is not None]
