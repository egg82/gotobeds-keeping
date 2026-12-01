"""Terms keyed on trust: for each term with `trust` on a reply of a visit placed on a played day, and for each band it
names, a steered run plays the patron's earlier visits so their trust lands in that band (`trust.py`), then plays the
visit into owing its work and takes a term of that kind (`terms.py`). The term taken must be this one: the band can
be reached where the term is offered, and the term written before it in the reply is not offered in its place."""

from gotobeds_app.content import Library
from gotobeds_app.engine import World

from ..run import play
from .check import SEED, Branch
from .placed import placed_days
from .steer import steered
from .terms import PREFIX
from .trust import trust_aims


def check_term_bands(library: Library, world: World, only: frozenset[str] | None = None,
                     states: frozenset[str] | None = None) -> list[Branch]:
    """One steered run per term with `trust` and band it names, on each placed visit offering it; `only` limits it to
    those visits, `states` to those bands."""
    out: list[Branch] = []
    days = placed_days(world)
    for v in world.content.visits:
        if v.id not in days or (only is not None and v.id not in only):
            continue
        terms = {t.id: t for r in v.on_outcome.values() for t in r.terms if t.trust}
        for term in terms.values():
            for band in (b for b in term.trust if states is None or b in states):
                aims = (*trust_aims(world, v.villager, band, days[v.id] - 1), (v.id, PREFIX + term.kind))
                run = play(library, SEED, f"term:{term.id}:{band}", days[v.id] + 1, using=steered(aims))
                taken = (v.id, term.id) in run.state.terms
                out.append(Branch(f"{term.id} on {v.id}", band, run, taken, f"{v.villager}'s trust"))
    return out
