"""Field readers every data parser shares (the calendar's and the content's). A reader raises `Fault(where, reason)`;
each public parser is wrapped in `faults_as(ItsFormatError)`, which re-raises a fault as that format's own error, so
one copy of the readers serves every format and callers only ever see the format's error class."""

from collections.abc import Callable, Mapping
from functools import wraps
from datetime import date
from typing import Any, TypeGuard


class Fault(ValueError):
    """A ValueError, as every format error is, so a parser's `except ValueError` around a reader sees it as before."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def faults_as[**P, R](error: Callable[[str, str], Exception]) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def wrap(fn: Callable[P, R]) -> Callable[P, R]:
        @wraps(fn)
        def inner(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return fn(*args, **kwargs)
            except Fault as f:
                raise error(f.where, f.reason) from None
        return inner
    return wrap


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def at(where: str, name: str) -> str:
    return f"{where}.{name}" if where else name


def mapping(data: Any, where: str) -> Mapping[str, Any]:
    """An object with free keys."""
    if not _is_map(data):
        raise Fault(where, "bad_type")
    return data


def obj(data: Any, where: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> Mapping[str, Any]:
    """An object with exactly the `required` keys and any of the `optional` ones."""
    m = mapping(data, where)
    for name in required:
        if name not in m:
            raise Fault(at(where, name), "missing_field")
    for name in m:
        if name not in required and name not in optional:
            raise Fault(at(where, str(name)), "unknown_field")
    return m


def listed(data: Any, where: str, min_len: int = 0) -> list[Any]:
    if not _is_list(data):
        raise Fault(where, "bad_type")
    if len(data) < min_len:
        raise Fault(where, "bad_value")
    return data


def text(data: Any, where: str) -> str:
    """A non-empty string; anything else, the empty string included, is `bad_type`."""
    if not isinstance(data, str) or not data:
        raise Fault(where, "bad_type")
    return data


def texts(data: Any, where: str, min_len: int = 0) -> tuple[str, ...]:
    return tuple(text(x, f"{where}[{i}]") for i, x in enumerate(listed(data, where, min_len)))


def choice(data: Any, where: str, allowed: tuple[str, ...]) -> str:
    if not isinstance(data, str):
        raise Fault(where, "bad_type")
    if data not in allowed:
        raise Fault(where, "bad_value")
    return data


def flag(data: Any, where: str) -> bool:
    if not isinstance(data, bool):
        raise Fault(where, "bad_type")
    return data


def count(data: Any, where: str, minimum: int = 1, maximum: int | None = None) -> int:
    """An int (never a bool) from `minimum` to `maximum` inclusive."""
    if type(data) is not int:
        raise Fault(where, "bad_type")
    if data < minimum or (maximum is not None and data > maximum):
        raise Fault(where, "bad_value")
    return data


def unique(ids: list[str], where: str) -> None:
    """`duplicate_id` at `where[i].id` for the first repeat."""
    seen: set[str] = set()
    for i, x in enumerate(ids):
        if x in seen:
            raise Fault(f"{where}[{i}].id", "duplicate_id")
        seen.add(x)


def month_day(data: Any, where: str) -> tuple[int, int]:
    """A yearly date "MM-DD" as (month, day); never 29 February."""
    md = text(data, where)
    try:
        parsed = date.fromisoformat(f"2025-{md}")  # 2025 is no leap year, so 02-29 is refused
    except ValueError:
        raise Fault(where, "bad_value") from None
    if len(md) != 5:
        raise Fault(where, "bad_value")
    return parsed.month, parsed.day
