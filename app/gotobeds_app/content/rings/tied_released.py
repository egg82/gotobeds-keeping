"""A ring that is released is the ring that was tied: for every ring a commission threads (`Ring.threading`) and a
releasing later unthreads, the releasing's cord (`unthreadings.json`) is one of the rings that hold in its threading
case, the same charms in the same places up to turning and flipping the cord. A ring a visit hangs and the wall only
renews is never retied (a renewal is one tap), so its cord is the keeping as it was hung and there is nothing to
compare.

`check_tied_released(content, threadings, unthreadings)`: `released_not_tied` at `unthreadings.<case id>` for the first
case on each such ring whose cord is not one of its threading's holding rings, detail the cord and each holding ring,
each as charm ids round the cord in canonical order (`minigames.ring.canonical`). A threading with a side effect
(`ring.Side`) ties its ring with or without the side subject, and a cord is written once, so no releasing may unthread
its ring: `side_released` at `unthreadings.<case id>`. Releasing such a ring needs a cord per way it was tied, each
freeing every subject it holds, so nothing hangs partial (docs/decisions/workings.md, "A working may win with a side
effect")."""

from collections.abc import Mapping

from ...engine import Content
from ...minigames import ring
from ..problem import Problem
from ..unthreadings import Unthreading

RELEASED_NOT_TIED = "released_not_tied"
SIDE_RELEASED = "side_released"


def check_tied_released(content: Content, threadings: Mapping[str, ring.Case],
                        unthreadings: Mapping[str, Unthreading]) -> tuple[Problem, ...]:
    tied = {r.id: r.threading for r in content.rings if r.threading is not None and r.threading in threadings}
    out: list[Problem] = []
    seen: set[str] = set()
    for case_id, u in unthreadings.items():
        threading = tied.get(u.ring)
        if threading is not None and threadings[threading].side is not None:
            out.append(Problem(f"unthreadings.{case_id}", SIDE_RELEASED))
            continue
        if threading is None or u.ring in seen:
            continue
        seen.add(u.ring)
        holding = sorted({ring.canonical(w.charms) for w in ring.winners(threadings[threading])})
        cord = ring.canonical(tuple(c.id for c in u.case.charms))
        if cord not in holding:
            out.append(Problem(f"unthreadings.{case_id}", RELEASED_NOT_TIED,
                               (" ".join(cord), *(" ".join(h) for h in holding))))
    return tuple(out)
