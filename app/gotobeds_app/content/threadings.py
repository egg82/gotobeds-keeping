"""The content's ring threading cases: a list of entries in the case format (`minigames.ring.case_from_data`), and the
check that every one passes the solver."""

from collections.abc import Iterator, Mapping
from typing import Any, TypeGuard

from ..engine import Content, ContentFormatError
from ..minigames import ring
from .checks import Problem


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def threadings_from_data(data: Any) -> dict[str, ring.Case]:
    """Each case in the list `data` by id. `ContentFormatError` at `threadings`, or at `threadings[i]` plus the case
    format's own path, with its reason; `duplicate_id` at `threadings[i].id`."""
    if not _is_list(data):
        raise ContentFormatError("threadings", "bad_type")
    out: dict[str, ring.Case] = {}
    for i, entry in enumerate(data):
        try:
            case = ring.case_from_data(entry)
        except ring.CaseFormatError as e:
            raise ContentFormatError(f"threadings[{i}].{e.where}" if e.where else f"threadings[{i}]", e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"threadings[{i}].id", "duplicate_id")
        out[case.id] = case
    return out


def check_rings(content: Content, threadings: Mapping[str, ring.Case]) -> tuple[Problem, ...]:
    """`unknown_id` at `rings[i].threading` for each ring whose threading case is not in `threadings`. A `calling_back`
    ring is held by the water: `calling_back_dated` at `rings[i].due`, `calling_back_threaded` at
    `rings[i].threading` or `calling_back_slack` at `rings[i].slack` when it carries any, and `works_calling_back` at
    `visits[i].on_outcome.<k>.works` for a reply working it. A reply's `lapses` names a ring its visit hangs that is not a
    calling back, or `lapses_not_hung` at `visits[i].on_outcome.<k>.lapses`. Any other ring needs a threading when a reply works it or no visit hangs it, since the shop ties it first
    (`missing_threading`); a ring a visit hangs and no reply works is only ever renewed from the wall, in one tap, and
    needs none. Its `due` comes with it only when a visit `hangs` it, worked before the shop had it (`missing_due`), and
    never when the shop is the first to tie it, since a ring is dated by the night it is threaded (`dated_unhung`)."""
    return tuple(_ring_problems(content, threadings))


def _ring_problems(content: Content, threadings: Mapping[str, ring.Case]) -> Iterator[Problem]:
    for i, r in enumerate(content.rings):
        if r.threading is not None and r.threading not in threadings:
            yield Problem(f"rings[{i}].threading", "unknown_id")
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
