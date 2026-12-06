"""The checks that tie the calling cases (`cases.py`) to the rings they hang, the stock they use and the visits that owe
them.

Problems, in order, per case in data order: `unknown_id` at `callings[i].ring` for a ring content does not have, and
`not_calling_back` there for one that is not a `calling_back` ring (a calling back hangs a ring held by the water);
for an everyday bottle, `everyday_reaches` at `callings[i].items[j]` for a `reach` item and at `callings[i].subjects[j]`
for a subject in the fen (an everyday bottle never uses the fen: docs/decisions/workings.md, "Every working has an
everyday form at the counter"); `unknown_id` at `callings[i].items[j].ingredient` for an ingredient content does not
have; `case_fails` at `callings.<case id>`, detail the solver's failure codes. Then per visit reply naming `calls`:
`unknown_id` at `visits[i].on_outcome.<k>.calls` for a case not here, `everyday_at_night` there for an everyday bottle,
and `owes_without_due` there when the visit has no `due_in_days`. Then per reply naming a `daylight` form: `unknown_form`
at `visits[i].on_outcome.<k>.daylight.kind` for a kind `engine.FORMS` has no rules for, `not_ask` at `.daylight` on a
visit that is not an ask, and for a `bottle` form: `unknown_id` at `.daylight.case` for a case not here, `not_everyday`
there for a calling back, and `outcome_mismatch` there when the case's `outcome` is not `<k>` (the result the bottle
records is the reply's key). Whether an ingredient a case needs can reach stock before its calling falls due is the
simulator's (`sim/callings.py`), since a foraged one comes only when asked for."""

from collections.abc import Iterator, Mapping

from ...engine import FORMS, Content, DaylightForm
from ...minigames import bottle
from ..problem import Problem
from .cases import BottleCalling


def _reaches(i: int, case: bottle.Case) -> Iterator[Problem]:
    for j, item in enumerate(case.items):
        if item.kind == "reach":
            yield Problem(f"callings[{i}].items[{j}]", "everyday_reaches")
    for j, subject in enumerate(case.subjects):
        if subject.fen:
            yield Problem(f"callings[{i}].subjects[{j}]", "everyday_reaches")


def _cases(content: Content, callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    rings = {r.id: r for r in content.rings}
    ingredients = {x.id for x in content.ingredients}
    for i, c in enumerate(callings.values()):
        if c.everyday:
            yield from _reaches(i, c.case)
        else:
            ring = rings.get(c.ring or "")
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
            if r.calls is not None:
                w = f"visits[{i}].on_outcome.{k}.calls"
                if r.calls not in callings:
                    yield Problem(w, "unknown_id")
                elif callings[r.calls].everyday:
                    yield Problem(w, "everyday_at_night")
                if v.due_in_days is None:
                    yield Problem(w, "owes_without_due")
            if r.daylight is not None:
                yield from _daylight(f"visits[{i}].on_outcome.{k}.daylight", v.kind, k, r.daylight, callings)


def _daylight(w: str, visit_kind: str, key: str, form: DaylightForm, callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    if form.kind not in FORMS:
        yield Problem(f"{w}.kind", "unknown_form")
    if visit_kind != "ask":
        yield Problem(w, "not_ask")
    if form.kind == "bottle":
        yield from _bottle(f"{w}.case", key, callings.get(form.case))


def _bottle(w: str, key: str, calling: BottleCalling | None) -> Iterator[Problem]:
    if calling is None:
        yield Problem(w, "unknown_id")
        return
    if not calling.everyday:
        yield Problem(w, "not_everyday")
    if calling.case.outcome != key:
        yield Problem(w, "outcome_mismatch")


def check_callings(content: Content, callings: Mapping[str, BottleCalling]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order."""
    return (*_cases(content, callings), *_replies(content, callings))
