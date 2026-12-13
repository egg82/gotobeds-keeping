"""The content's diagnosis cases: a list of entries in the case format (`minigames.diagnosis.case_from_data`), each with an
optional `serious` (`true` only) marking a case that worsens untreated (docs/decisions/counter.md, "A serious case let
down is echoed by its ailment")."""

from collections.abc import Mapping
from typing import Any, TypeGuard

from ..engine import ContentFormatError
from ..minigames.diagnosis import Case, CaseFormatError, case_from_data


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _serious(entry: Any, w: str) -> bool:
    if not _is_map(entry) or "serious" not in entry:
        return False
    if entry["serious"] is not True:
        raise ContentFormatError(f"{w}.serious", "bad_value")
    return True


def serious_of(data: Any) -> frozenset[str]:
    """The ids of the entries `cases_from_data` reads from `data` that are marked `serious`; `bad_value` at
    `cases[i].serious` for anything but `true`."""
    return frozenset(e["id"] for i, e in enumerate(data) if _serious(e, f"cases[{i}]"))


def cases_from_data(data: Any) -> dict[str, Case]:
    """Each case in the list `data` by id, `serious` aside. `ContentFormatError` at `cases`, or at `cases[i]` plus the
    case format's own path (`cases[0].features`), with the case format's reason; `duplicate_id` at `cases[i].id`."""
    if not _is_list(data):
        raise ContentFormatError("cases", "bad_type")
    out: dict[str, Case] = {}
    for i, entry in enumerate(data):
        if _is_map(entry):
            entry = {k: v for k, v in entry.items() if k != "serious"}
        try:
            case = case_from_data(entry)
        except CaseFormatError as e:
            raise ContentFormatError(f"cases[{i}].{e.where}" if e.where else f"cases[{i}]", e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"cases[{i}].id", "duplicate_id")
        out[case.id] = case
    return out
