"""The content's ring threading cases: a list of entries in the case format (`minigames.ring.case_from_data`), and the
check that every one passes the solver."""

from collections.abc import Mapping
from typing import Any, TypeGuard

from ..engine import ContentFormatError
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


def check_threadings(threadings: Mapping[str, ring.Case]) -> tuple[Problem, ...]:
    """`case_fails` at `threadings.<case id>` for each case `ring.check_case` does not pass, detail its failure codes."""
    return tuple(Problem(f"threadings.{case_id}", "case_fails", verdict.failures)
                 for case_id, case in threadings.items() if not (verdict := ring.check_case(case)).ok)
