"""The checks that tie the calling cases (`cases.py`) to the rings they hang, the stock they use and the visits that owe
them.

Problems, in order, per case in data order: `unknown_id` at `callings[i].ring` for a ring content does not have, and
`not_calling_back` there for one that is not a `calling_back` ring (a calling back hangs a ring held by the water);
`unknown_id` at `callings[i].items[j].ingredient` for an ingredient content does not have; `case_fails` at
`callings.<case id>`, detail the solver's failure codes. Then per visit reply naming `calls`: `unknown_id` at
`visits[i].on_outcome.<k>.calls` for a case not here and `owes_without_due` there when the visit has no
`due_in_days`. Whether an ingredient a case needs can reach stock before its calling falls due is the simulator's
(`sim/callings.py`), since a foraged one comes only when asked for."""

from collections.abc import Iterator, Mapping

from ...engine import Content
from ...minigames import bottle
from ..problem import Problem
from .cases import BottleCalling


def _cases(content: Content, callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    rings = {r.id: r for r in content.rings}
    ingredients = {x.id for x in content.ingredients}
    for i, c in enumerate(callings.values()):
        ring = rings.get(c.ring)
        if ring is None:
            yield Problem(f"callings[{i}].ring", "unknown_id")
        elif not ring.calling_back:
            yield Problem(f"callings[{i}].ring", "not_calling_back")
        for j, item in enumerate(c.case.items):
            if item.ingredient is not None and item.ingredient not in ingredients:
                yield Problem(f"callings[{i}].items[{j}].ingredient", "unknown_id")
        failures = bottle.check_case(c.case).failures
        if failures:
            yield Problem(f"callings.{c.case.id}", "case_fails", failures)


def _replies(content: Content, callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            if r.calls is None:
                continue
            w = f"visits[{i}].on_outcome.{k}.calls"
            if r.calls not in callings:
                yield Problem(w, "unknown_id")
            if v.due_in_days is None:
                yield Problem(w, "owes_without_due")


def check_callings(content: Content, callings: Mapping[str, BottleCalling]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order."""
    return (*_cases(content, callings), *_replies(content, callings))
