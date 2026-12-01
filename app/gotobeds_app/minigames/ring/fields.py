"""The format checks the case and guide parsers share. Every failure is a `CaseFormatError` naming where and why."""
from collections.abc import Mapping
from typing import Any, TypeGuard


class CaseFormatError(ValueError):
    """The data is not a ring case. `where` is the path to the offending part (`charms[1].kind`), `reason` a code:
    `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `unknown_id`, `too_few`, `too_many`."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def at(where: str, name: str) -> str:
    return f"{where}.{name}" if where else name


def obj(data: Any, where: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> Mapping[str, Any]:
    """`data` as a mapping with every `required` field and nothing outside `required` and `optional`."""
    if not _is_map(data):
        raise CaseFormatError(where, "bad_type")
    for name in required:
        if name not in data:
            raise CaseFormatError(at(where, name), "missing_field")
    for name in data:
        if name not in required and name not in optional:
            raise CaseFormatError(at(where, str(name)), "unknown_field")
    return data


def text(data: Any, where: str) -> str:
    if not isinstance(data, str) or not data:
        raise CaseFormatError(where, "bad_type")
    return data


def count(data: Any, where: str, low: int, high: int) -> int:
    """An int (never a bool) from `low` to `high`; `too_few` or `too_many` outside them."""
    if not isinstance(data, int) or isinstance(data, bool):
        raise CaseFormatError(where, "bad_type")
    if data < low:
        raise CaseFormatError(where, "too_few")
    if data > high:
        raise CaseFormatError(where, "too_many")
    return data


def rows(data: Any, where: str) -> list[Any]:
    if not _is_list(data):
        raise CaseFormatError(where, "bad_type")
    return data


def mapping(data: Any, where: str) -> Mapping[str, Any]:
    if not _is_map(data):
        raise CaseFormatError(where, "bad_type")
    return data


def choice(data: Any, where: str, allowed: tuple[str, ...]) -> str:
    if not isinstance(data, str):
        raise CaseFormatError(where, "bad_type")
    if data not in allowed:
        raise CaseFormatError(where, "bad_value")
    return data


def unique(ids: list[str], where: str) -> None:
    if len(set(ids)) != len(ids):
        raise CaseFormatError(where, "duplicate_id")
