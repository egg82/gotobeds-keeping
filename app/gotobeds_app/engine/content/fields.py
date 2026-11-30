"""Field readers the content parsers share. Each raises `ContentFormatError(where, reason)` naming the offending part."""

from collections.abc import Mapping
from typing import Any, TypeGuard

SOURCES = ("bible", "draft")


class ContentFormatError(ValueError):
    """The data is not content. `where` is the path to the offending part (`visits[1].outcomes.slept.line`), `reason`
    a code: `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `conflicting_fields`."""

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
    if not _is_map(data):
        raise ContentFormatError(where, "bad_type")
    for name in required:
        if name not in data:
            raise ContentFormatError(at(where, name), "missing_field")
    for name in data:
        if name not in required and name not in optional:
            raise ContentFormatError(at(where, str(name)), "unknown_field")
    return data


def mapping(data: Any, where: str) -> Mapping[str, Any]:
    """A JSON object with free keys."""
    if not _is_map(data):
        raise ContentFormatError(where, "bad_type")
    return data


def listed(data: Any, where: str, min_len: int = 0) -> list[Any]:
    if not _is_list(data):
        raise ContentFormatError(where, "bad_type")
    if len(data) < min_len:
        raise ContentFormatError(where, "bad_value")
    return data


def text(data: Any, where: str) -> str:
    if not isinstance(data, str) or not data:
        raise ContentFormatError(where, "bad_type")
    return data


def texts(data: Any, where: str, min_len: int = 0) -> tuple[str, ...]:
    return tuple(text(x, f"{where}[{i}]") for i, x in enumerate(listed(data, where, min_len)))


def choice(data: Any, where: str, allowed: tuple[str, ...]) -> str:
    if not isinstance(data, str):
        raise ContentFormatError(where, "bad_type")
    if data not in allowed:
        raise ContentFormatError(where, "bad_value")
    return data


def flag(data: Any, where: str) -> bool:
    if not isinstance(data, bool):
        raise ContentFormatError(where, "bad_type")
    return data


def count(data: Any, where: str, minimum: int = 1) -> int:
    if type(data) is not int:
        raise ContentFormatError(where, "bad_type")
    if data < minimum:
        raise ContentFormatError(where, "bad_value")
    return data


def source(data: Mapping[str, Any], where: str) -> str:
    return choice(data["source"], at(where, "source"), SOURCES)


def unique(ids: list[str], where: str) -> None:
    """`duplicate_id` at `where[i].id` for the first repeat."""
    seen: set[str] = set()
    for i, x in enumerate(ids):
        if x in seen:
            raise ContentFormatError(f"{where}[{i}].id", "duplicate_id")
        seen.add(x)
