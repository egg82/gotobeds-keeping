"""What each charm of a winning plan does as it comes off, in the reading's own terms: the line a derived walk gives as
the step's why (`solver.walk`)."""
from .model import Case, Plan
from .rules import reading


def finished(case: Case, taken: tuple[str, ...]) -> dict[str, str]:
    """For each charm of the winning plan `taken`, what its coming off does: the subjects it frees, else that the cord closes
    up round the gap."""
    out: dict[str, str] = {}
    freed = set(reading(case, Plan(())).fates)
    for n, charm in enumerate(taken):
        now = set(reading(case, Plan(taken[:n + 1])).fates)
        name = next(c.name for c in case.charms if c.id == charm)
        who = [s.name for s in case.subjects if s.id in now - freed]
        out[charm] = f"{name} comes off, freeing {' and '.join(who)}." if who else f"{name} comes off, and the cord closes up round the gap."
        freed = now
    return out
