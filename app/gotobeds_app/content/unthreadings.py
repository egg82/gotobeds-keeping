"""The content's releasing cases: a list of entries in the unthreading case format
(`minigames.ring.unthread.case_from_data`) plus `ring`, the content ring each releases from, and the checks that tie
them to the rings and the visits that owe them. As a case runs from the ring as it hangs, a second releasing on the
same ring authors the ring as the first left it.

`ContentFormatError` at `unthreadings` or `unthreadings[i]` plus the case format's path; `missing_field` at
`unthreadings[i].ring`; `duplicate_id` at `unthreadings[i].id`. Checks, in order: `unknown_id` at
`unthreadings[i].ring` for a ring content does not have; `case_fails` at `unthreadings.<case id>`, detail the solver's
failure codes; then per visit reply naming `releases`, `unknown_id` at `visits[i].on_outcome.<k>.releases` for a case
not here and `owes_without_due` there when the visit has no `due_in_days`."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, TypeGuard

from ..engine import Content, ContentFormatError
from ..minigames.ring import unthread
from .problem import Problem


@dataclass(frozen=True)
class Unthreading:
    ring: str
    case: unthread.Case


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def unthreadings_from_data(data: Any) -> dict[str, Unthreading]:
    """Each entry in the list `data` by case id, or `ContentFormatError` (module docstring)."""
    if not _is_list(data):
        raise ContentFormatError("unthreadings", "bad_type")
    out: dict[str, Unthreading] = {}
    for i, entry in enumerate(data):
        w = f"unthreadings[{i}]"
        if not _is_map(entry):
            raise ContentFormatError(w, "bad_type")
        ring = entry.get("ring")
        if not isinstance(ring, str) or not ring:
            raise ContentFormatError(f"{w}.ring", "missing_field" if ring is None else "bad_type")
        try:
            case = unthread.case_from_data({k: v for k, v in entry.items() if k != "ring"})
        except unthread.CaseFormatError as e:
            raise ContentFormatError(f"{w}.{e.where}" if e.where else w, e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"{w}.id", "duplicate_id")
        out[case.id] = Unthreading(ring, case)
    return out


def _replies(content: Content, unthreadings: Mapping[str, Unthreading]) -> Iterator[Problem]:
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            if r.releases is None:
                continue
            w = f"visits[{i}].on_outcome.{k}.releases"
            if r.releases not in unthreadings:
                yield Problem(w, "unknown_id")
            if v.due_in_days is None:
                yield Problem(w, "owes_without_due")


def check_unthreadings(content: Content, unthreadings: Mapping[str, Unthreading]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order."""
    rings = {r.id for r in content.rings}
    found = [Problem(f"unthreadings[{i}].ring", "unknown_id") for i, u in enumerate(unthreadings.values())
             if u.ring not in rings]
    found += [Problem(f"unthreadings.{case_id}", "case_fails", check.failures)
              for case_id, u in unthreadings.items() if not (check := unthread.check_case(u.case)).ok]
    return (*found, *_replies(content, unthreadings))
