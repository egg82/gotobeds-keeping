"""The content's ring threading cases: a list of entries in the case format (`minigames.ring.case_from_data`), each
with an optional `everyday` (default false) marking a daylight knot, tied at the counter for a customer and hanging no
ring (docs/decisions/workings.md, "Every working has an everyday form at the counter"), and is tied on an open thread
(`Case.open`); and the checks that every one
passes the solver, that rings name only the threadings that hang, and that a knot records its reply's key."""

from collections.abc import Iterator, Mapping
from dataclasses import replace
from typing import Any, TypeGuard

from ..engine import Content, ContentFormatError, Visit
from ..minigames import ring
from .checks import Problem


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _everyday(entry: Any, w: str) -> bool:
    everyday = entry.get("everyday", False) if _is_map(entry) else False
    if not isinstance(everyday, bool):
        raise ContentFormatError(f"{w}.everyday", "bad_type")
    return everyday


def knots_of(data: Any) -> frozenset[str]:
    """The ids of the entries `threadings_from_data` reads from `data` that are marked `everyday`: the daylight knots."""
    return frozenset(e["id"] for i, e in enumerate(data) if _everyday(e, f"threadings[{i}]"))


def threadings_from_data(data: Any) -> dict[str, ring.Case]:
    """Each case in the list `data` by id, knots included. `ContentFormatError` at `threadings`, or at `threadings[i]`
    plus the case format's own path, with its reason; `bad_type` at `threadings[i].everyday`; `duplicate_id` at
    `threadings[i].id`; `bad_value` at `threadings[i].side` for a knot with a side effect (a knot is paid in hours, and
    a side effect's price is a year)."""
    if not _is_list(data):
        raise ContentFormatError("threadings", "bad_type")
    out: dict[str, ring.Case] = {}
    for i, entry in enumerate(data):
        w = f"threadings[{i}]"
        everyday = _everyday(entry, w)
        if _is_map(entry):
            entry = {k: v for k, v in entry.items() if k != "everyday"}
        try:
            case = ring.case_from_data(entry)
        except ring.CaseFormatError as e:
            raise ContentFormatError(f"threadings[{i}].{e.where}" if e.where else f"threadings[{i}]", e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"threadings[{i}].id", "duplicate_id")
        if everyday and case.side is not None:
            raise ContentFormatError(f"threadings[{i}].side", "bad_value")
        out[case.id] = replace(case, open=everyday)
    return out


def check_rings(content: Content, threadings: Mapping[str, ring.Case]) -> tuple[Problem, ...]:
    """`unknown_id` at `rings[i].threading` for each ring whose threading case is not in `threadings`. A `calling_back`
    ring is held by the water: `calling_back_dated` at `rings[i].due`, `calling_back_threaded` at
    `rings[i].threading` or `calling_back_slack` at `rings[i].slack` when it carries any, and `works_calling_back` at
    `visits[i].on_outcome.<k>.works` for a reply working it. A reply's `lapses` names a ring its visit hangs that is not a
    calling back, or `lapses_not_hung` at `visits[i].on_outcome.<k>.lapses`. Any other ring needs a threading when a reply works it or no visit hangs it, since the shop ties it first
    (`missing_threading`); a ring a visit hangs and no reply works is only ever renewed from the wall, in one tap, and
    needs none. Its `due` comes with it only when a visit `hangs` it, worked before the shop had it (`missing_due`), and
    never when the shop is the first to tie it, since a ring is dated by the night it is threaded (`dated_unhung`). A ring
    that can give way in play says what comes back (`gives_way`): needed with its `due` (`missing_gives_way`), refused
    without one (`gives_way_undated`)."""
    return tuple(_ring_problems(content, threadings))


def _ring_problems(content: Content, threadings: Mapping[str, ring.Case]) -> Iterator[Problem]:
    for i, r in enumerate(content.rings):
        if r.threading is not None and r.threading not in threadings:
            yield Problem(f"rings[{i}].threading", "unknown_id")
        if r.due is not None and r.gives_way is None:
            yield Problem(f"rings[{i}].gives_way", "missing_gives_way")
        elif r.due is None and r.gives_way is not None:
            yield Problem(f"rings[{i}].gives_way", "gives_way_undated")
        if r.calling_back:
            if r.due is not None:
                yield Problem(f"rings[{i}].due", "calling_back_dated")
            if r.threading is not None:
                yield Problem(f"rings[{i}].threading", "calling_back_threaded")
            if r.slack is not None:
                yield Problem(f"rings[{i}].slack", "calling_back_slack")
        else:
            hung = any(r.id in v.hangs for v in content.visits)
            if hung and r.due is None:
                yield Problem(f"rings[{i}].due", "missing_due")
            elif not hung and r.due is not None:
                yield Problem(f"rings[{i}].due", "dated_unhung")
            worked = any(reply.works == r.id for v in content.visits for reply in v.on_outcome.values())
            if r.threading is None and (worked or not hung):
                yield Problem(f"rings[{i}].threading", "missing_threading")
    held = {r.id for r in content.rings if r.calling_back}
    for i, v in enumerate(content.visits):
        for k, reply in v.on_outcome.items():
            if reply.works in held:
                yield Problem(f"visits[{i}].on_outcome.{k}.works", "works_calling_back")
            if reply.lapses is not None and (reply.lapses not in v.hangs or reply.lapses in held):
                yield Problem(f"visits[{i}].on_outcome.{k}.lapses", "lapses_not_hung")


def check_threadings(threadings: Mapping[str, ring.Case]) -> tuple[Problem, ...]:
    """`case_fails` at `threadings.<case id>` for each case `ring.check_case` does not pass, detail its failure codes."""
    return tuple(Problem(f"threadings.{case_id}", "case_fails", verdict.failures)
                 for case_id, case in threadings.items() if not (verdict := ring.check_case(case)).ok)


def check_knots(content: Content, threadings: Mapping[str, ring.Case], knots: frozenset[str]) -> tuple[Problem, ...]:
    """A daylight knot hangs nothing and ties nobody: `everyday_threaded` at `rings[i].threading` for a ring whose
    threading is a knot. Per reply whose `daylight` form is a `knot` of a case here (the result the knot records is a
    reply's key): `outcome_mismatch` at `visits[i].on_outcome.<k>.daylight.case` when `<k>` is not an outcome the case
    holds with, and `outcome_unreplied` there, detail the outcome, for an outcome of the case no reply of the visit is
    keyed on. `one_outcome` at `threadings.<case id>.holds` for an unguided knot that wins both rooted and loose and
    records one outcome for both (docs/decisions/workings.md, "Every working has an everyday form at the counter"). A
    knot naming a threading that is not a knot is `daylight/checks.py`'s `unknown_id`."""
    found = [Problem(f"rings[{i}].threading", "everyday_threaded") for i, r in enumerate(content.rings) if r.threading in knots]
    for i, v in enumerate(content.visits):
        for k, reply in v.on_outcome.items():
            form = reply.daylight
            case = threadings.get(form.case) if form is not None and form.kind == "knot" and form.case in knots else None
            if case is None:
                continue
            where = f"visits[{i}].on_outcome.{k}.daylight.case"
            if k not in case.outcomes:
                found.append(Problem(where, "outcome_mismatch"))
            if k == _first_naming(v, case.id):
                found.extend(Problem(where, "outcome_unreplied", (o,)) for o in case.outcomes if o not in v.on_outcome)
    found.extend(Problem(f"threadings.{k}.holds", "one_outcome") for k in sorted(knots) if _one_outcome(threadings[k]))
    return tuple(found)


def _first_naming(visit: Visit, case_id: str) -> str:
    return next(k for k, r in visit.on_outcome.items() if r.daylight is not None and r.daylight.kind == "knot" and r.daylight.case == case_id)


def _one_outcome(case: ring.Case) -> bool:
    """An unguided case with a verdict that wins both rooted and loose, recorded as one outcome."""
    won = ring.winners(case)
    return case.guide is None and any(v not in case.rooted and len({r.rooted for r in won if r.verdict == v}) == 2
                                      for v in case.holds)
