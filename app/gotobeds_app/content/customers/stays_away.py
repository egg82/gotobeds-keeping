"""Nobody is kept away for good (docs/decisions/counter.md, "The front room's ordinary customers"): a villager of the
customer pool whose patron promise breaks is not drawn until the scene that answers it has gone (`engine/counter/lapsing/stays_away.py`), so every promise that can break for such a villager needs an answer that
can still go afterwards.

- `no_answer` at `visits[i]`, detail the reply's outcome, for a reply that owes work, of a non-pool visit of a pool
  villager, with no answering scene (`answering`) placed on a played day after its last possible break (its latest placed
  day plus its `due_in_days`), or that `stays_until` a late call-back: that mends the promise, and an answer reading it
  `lapsed` or `none` then never goes."""

from collections.abc import Iterator

from ...engine import Content
from ...engine.counter.lapsing.stays_away import answering
from ..problem import Problem


def _days(content: Content) -> dict[str, set[int]]:
    """The played days each beat is placed on, a scene's variants counting for it."""
    out = dict[str, set[int]]()
    for d in content.days.played:
        for beats in d.beats.values():
            for b in beats:
                out.setdefault(b, set()).add(d.day)
    return out


def check_stays_away(content: Content) -> Iterator[Problem]:
    pool = content.customers
    if pool is None:
        return
    villagers = {x.villager for v in pool.visits if (x := content.visit_by_id.get(v)) is not None}
    placed, answers = _days(content), answering(content)
    for i, v in enumerate(content.visits):
        if v.id in pool.visits or v.villager not in villagers:
            continue
        broke = max(placed.get(v.id, {0})) + (v.due_in_days or 0)
        after = any(v.id in answers.get(s.id, ()) and any(d > broke for b in (s.id, *s.variants) for d in placed.get(b, ()))
                    for s in content.scenes)
        yield from (Problem(f"visits[{i}]", "no_answer", (o,)) for o, r in v.on_outcome.items()
                    if r.owes_work and (r.stays_until is not None or not after))
