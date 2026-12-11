"""What each charm of a finished ring does, in the reading's own terms: the line a derived walk gives as the step's why
(`solver.walk`). A charm that acts on nothing has no line."""
from .model import Case, Plan
from .rules import neighbours, reading

VERBS = {"hold": "holds", "free": "frees", "root": "roots"}


def finished(case: Case, ring: tuple[str, ...]) -> dict[str, str]:
    """For each charm of the full `ring` that does something, what it does once the ring is done."""
    read = reading(case, Plan(ring))
    subject = {s.id: s.name for s in case.subjects}
    out: dict[str, str] = {}
    for i, cid in enumerate(ring):
        charm = case.charm(cid)
        if i in read.quiet:
            out[cid] = f"{charm.name} goes quiet, since a lead charm is beside it."
        elif charm.kind == "name" and charm.names is not None:
            out[cid] = f"{charm.name} names {subject[charm.names]}."
        elif charm.kind == "lead":
            if any(j in read.quiet for j in neighbours(ring, i, not case.open)):
                out[cid] = f"{charm.name} dulls the charms beside it."
        elif charm.kind in VERBS:
            on = list(dict.fromkeys(subject[a.subject] for a in read.acts if a.by == i))
            if on:
                out[cid] = f"{charm.name} {VERBS[charm.kind]} {' and '.join(on)}."
    return out
