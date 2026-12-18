"""Trust branches: for each beat whose `when` is on a patron's trust, placed on a played day, and for each band it names,
a steered run plays the patron's earlier visits so their trust lands in that band, and plays on to the day after the
beat's day. The beat must come (it can only come while the band holds), and every invariant holds on the way."""

from gotobeds_app.engine import Visit, When, World, read_of
from gotobeds_app.engine.standing.pages import finishing_piece
from gotobeds_app.engine.standing.patrons import BOND, worth

from .placed import LET_GO, placed_before, placed_days
from .steer import Aim

def best(visit: Visit, among: frozenset[str] | None = None) -> str:
    """The outcome that earns `visit`'s patron the most trust, or the let-go aim when no reply concludes on its own
    reply alone (a keeping's result is its threading's, which the steered player does not choose). Of equals, the first
    in the data, so a second humane response never displaces the one listed first. With `among`, only those outcomes
    are weighed."""
    order = ("real_problem", "request")
    found = [(order.index(r.meets), i, o) for i, (o, r) in enumerate(visit.on_outcome.items())
             if r.meets in order and r.works is None and (among is None or o in among)]
    return min(found)[2] if found else LET_GO[visit.kind]


def trust_aims(world: World, patron: str, band: str, day: int) -> tuple[Aim, ...]:
    """Aims for `patron`'s visits placed on or before `day`: `"close"` serves each for the most trust; `"wary"`
    leaves the first that can owe work owed (so the promise lapses) and lets the rest go; `"even"` lets every one go."""
    visits = placed_before(world, patron, day)
    if band == "close":
        return tuple((v.id, best(v)) for v in visits)
    owing = next((v.id for v in visits if band == "wary" and any(r.owes_work for r in v.on_outcome.values())), None)
    return tuple((v.id, "owed" if v.id == owing else LET_GO[v.kind]) for v in visits)


def bond_aims(world: World, patron: str, day: int) -> tuple[Aim, ...]:
    """Aims for `patron`'s visits placed on or before `day` that hold their trust at the bond and no higher: each served
    by the outcome that earns least while still reaching the bond, or the most while none does, until it is reached, then
    each let go; the visit that finishes their way is served as `"close"` serves it. A mix plays only while its second
    patron is trusted three-quarters as much as its first, which two patrons each served for the most trust rarely are."""
    days, piece = placed_days(world), finishing_piece(world, patron)
    finisher = piece.learned.beat if piece is not None and isinstance(piece.learned, When) else None
    total, out = 0, list[Aim]()
    for v in sorted(placed_before(world, patron, day), key=lambda v: days[v.id]):
        earns = [(worth(r), i, o) for i, (o, r) in enumerate(v.on_outcome.items()) if r.works is None]
        if v.id == finisher or not earns or total >= BOND:
            out.append((v.id, best(v) if v.id == finisher else LET_GO[v.kind]))
            continue
        enough = [e for e in earns if total + e[0] >= BOND]
        pick = min(enough) if enough else min(earns, key=lambda e: (-e[0], e[1]))
        total += pick[0]
        out.append((v.id, pick[2]))
    return tuple(out)


SHORT = ("even", "wary", "close")
"""The band a run holds a patron's trust in to keep it out of the bands a `when` names: the first of these it does not."""


def short_aims(world: World, first: str) -> tuple[Aim, ...] | None:
    """Aims that keep visit `first` from coming on its day, so it stands unmet: each condition of its `when`, all on
    trust, held in a band it does not name as of the day before; None when it has no `when` or one on anything else."""
    when, day = read_of(world, first), placed_days(world).get(first)
    if when is None or day is None or any(c.trust is None for c in when.conditions):
        return None
    out: list[Aim] = []
    for c in when.conditions:
        band = next((b for b in SHORT if b not in c.states), None)
        if band is None:
            return None
        out += trust_aims(world, c.trust or "", band, day - 1)
    return tuple(out)
