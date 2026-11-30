"""The content's diagnosis cases: a list of entries in the case format (`minigames.diagnosis.case_from_data`)."""

from typing import Any, TypeGuard

from ..engine import ContentFormatError
from ..minigames.diagnosis import Case, CaseFormatError, case_from_data


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def cases_from_data(data: Any) -> dict[str, Case]:
    """Each case in the list `data` by id. `ContentFormatError` at `cases`, or at `cases[i]` plus the case format's own
    path (`cases[0].features`), with the case format's reason; `duplicate_id` at `cases[i].id`."""
    if not _is_list(data):
        raise ContentFormatError("cases", "bad_type")
    out: dict[str, Case] = {}
    for i, entry in enumerate(data):
        try:
            case = case_from_data(entry)
        except CaseFormatError as e:
            raise ContentFormatError(f"cases[{i}].{e.where}" if e.where else f"cases[{i}]", e.reason) from None
        if case.id in out:
            raise ContentFormatError(f"cases[{i}].id", "duplicate_id")
        out[case.id] = case
    return out
