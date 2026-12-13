"""The checks that tie the calling cases (`cases.py`) to the rings they hang, the stock they use and the visits that owe
them.

Problems, in order, per case in data order: `unknown_id` at `callings[i].ring` for a ring content does not have, and
`not_calling_back` there for one that is not a `calling_back` ring (a calling back hangs a ring held by the water);
for an everyday bottle, `everyday_reaches` at `callings[i].items[j]` for a `reach` item and at `callings[i].subjects[j]`
for a subject in the fen (an everyday bottle never uses the fen: docs/decisions/workings.md, "Every working has an
everyday form at the counter"), and `side_not_household` at `callings[i].side`, detail the kind, for a side subject
that is not an animal or a thing (a side falls on the asker's household, never a person: "A working may win with a side
effect"); `unknown_id` at `callings[i].items[j].ingredient` for an ingredient content does not
have; `case_fails` at `callings.<case id>`, detail the solver's failure codes. Then across cases (no two bottles share an
answer, #838): `same_answer` at `callings.<case id>`, detail the case before it in the file, for two cases whose clean
winning bottles (never the side winners, which are not the case's answer), read as item kinds bottom first (the laid layers included), have one in common, unless one of the two says
`repeats` the other; `unknown_id` at `callings.<case id>.repeats` for a `repeats` naming no case, and
`stale_repeats` there for one naming a case it no longer shares an answer with. Then per visit reply naming `calls`:
`unknown_id` at `visits[i].on_outcome.<k>.calls` for a case not here, `everyday_at_night` there for an everyday bottle,
and `owes_without_due` there when the visit has no `due_in_days`. Then per reply whose `daylight` form is a `bottle` of a case here: `not_everyday` at
`visits[i].on_outcome.<k>.daylight.case` for a calling back, `outcome_mismatch` there when `<k>` is neither the case's `outcome` nor its side's (the result the bottle records is the reply's key), and, at the first reply naming the case, `outcome_unreplied`, detail the outcome, for one of the two no reply of the visit is keyed on. What
holds for every daylight form is `daylight/checks.py`. Whether an ingredient a case needs can reach stock before its calling falls due is the
simulator's (`sim/callings.py`), since a foraged one comes only when asked for."""

from collections.abc import Iterator, Mapping

from ...engine import Content, Visit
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


SIDE_KINDS = ("animal", "thing")
"""What a side subject may be: the asker's household's own, never a person or a harm."""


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
        if c.case.side is not None and (kind := c.case.subject(c.case.side.subject).kind) not in SIDE_KINDS:
            yield Problem(f"callings[{i}].side", "side_not_household", (kind,))
        for j, item in enumerate(c.case.items):
            if item.ingredient is not None and item.ingredient not in ingredients:
                yield Problem(f"callings[{i}].items[{j}].ingredient", "unknown_id")
        failures = bottle.check_case(c.case).failures
        if failures:
            yield Problem(f"callings.{c.case.id}", "case_fails", failures)


def _answers(callings: Mapping[str, BottleCalling]) -> dict[str, set[tuple[str, ...]]]:
    return {id: {tuple(c.case.item(x).kind for x in w) for w in bottle.winners(c.case)} for id, c in callings.items()}


def _twins(callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    answers = _answers(callings)
    for id, c in callings.items():
        if c.repeats is not None and c.repeats not in callings:
            yield Problem(f"callings.{id}.repeats", "unknown_id")
        elif c.repeats is not None and not answers[id] & answers[c.repeats]:
            yield Problem(f"callings.{id}.repeats", "stale_repeats", (c.repeats,))
    ids = list(callings)
    for n, id in enumerate(ids):
        for before in ids[:n]:
            exempt = callings[id].repeats == before or callings[before].repeats == id
            if answers[id] & answers[before] and not exempt:
                yield Problem(f"callings.{id}", "same_answer", (before,))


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
            if r.daylight is not None and r.daylight.kind == "bottle":
                yield from _bottle(f"visits[{i}].on_outcome.{k}.daylight.case", k, v, callings.get(r.daylight.case))


def _bottle(w: str, key: str, visit: Visit, calling: BottleCalling | None) -> Iterator[Problem]:
    if calling is None:
        return
    if not calling.everyday:
        yield Problem(w, "not_everyday")
    case = calling.case
    outcomes = (case.outcome, *((case.side.outcome,) if case.side is not None else ()))
    if key not in outcomes:
        yield Problem(w, "outcome_mismatch")
    first = next(k for k, r in visit.on_outcome.items() if r.daylight is not None and r.daylight.kind == "bottle"
                 and r.daylight.case == case.id)
    if key == first:
        yield from (Problem(w, "outcome_unreplied", (o,)) for o in outcomes if o not in visit.on_outcome)


def check_callings(content: Content, callings: Mapping[str, BottleCalling]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order."""
    return (*_cases(content, callings), *_twins(callings), *_replies(content, callings))
