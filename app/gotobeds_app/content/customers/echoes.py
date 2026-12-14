"""Every ordinary customer who can be let down has their echoes (docs/decisions/counter.md, "An ordinary customer let
down is echoed"): once the pool has `echoes`, a villager with a pool visit has a scene whose `when` on `pool` names
`"left"`, and one with a pool visit that hands a remedy over (an owed visit) also has scenes naming `"let_go"` and
`"none"`. A villager with no pool visit, or none owed, needs none of those it cannot reach. A scene keyed on an
`ailment` echoes only serious endings, so it stands in for none of these.

- `no_echo` at `customers.echoes`, detail the villager and the result, for each such scene missing."""

from collections.abc import Iterator

from ...engine import Content, read_when
from ..problem import Problem


def check_echoes(content: Content) -> Iterator[Problem]:
    pool = content.customers
    if pool is None or pool.echoes is None:
        return
    visits = [v for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None]
    owed = {v.villager for v in visits if any(r.hands_over is not None for r in v.on_outcome.values())}
    named = {(c.pool, x) for s in content.scenes if (w := read_when(content, s)) is not None for c in w.conditions
             if c.pool is not None and c.ailment is None for x in c.states}
    for villager in sorted({v.villager for v in visits}):
        for result in ("left", "let_go", "none") if villager in owed else ("left",):
            if (villager, result) not in named:
                yield Problem("customers.echoes", "no_echo", (villager, result))
