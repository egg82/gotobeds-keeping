"""The JSON-shaped form of a frozen value (`state.py`, `state_to_wire`): a dataclass is an object of its fields, a tuple a
list, an enum its value. Reading it back checks the shape against the type hints, one reader built per hint and kept, so
a type's hints are read once rather than at every value."""

from collections.abc import Callable
from dataclasses import fields, is_dataclass
from enum import Enum
from functools import cache
from types import NoneType, UnionType
from typing import Any, TypeGuard, Union, get_args, get_origin, get_type_hints

type Wire = dict[str, object]
Reader = Callable[[object], object]


def encode_fields(value: Any) -> Wire:
    """`value`, a dataclass, as an object of its fields."""
    return {f.name: _encode(getattr(value, f.name)) for f in fields(value)}


def _encode(value: object) -> object:
    if is_dataclass(value) and not isinstance(value, type):
        return encode_fields(value)
    if isinstance(value, Enum):
        return value.value
    if _is_tuple(value):
        return [_encode(v) for v in value]
    if value is None or isinstance(value, (bool, int, str)):
        return value
    raise ValueError(f"no stored form for {type(value).__name__}")


def decode(hint: Any, data: object) -> object:
    """`data` read back as `hint`; ValueError for data of any other shape."""
    return _reader(hint)(data)


@cache
def _reader(hint: Any) -> Reader:
    origin, args = get_origin(hint), get_args(hint)
    if origin in (Union, UnionType):
        return _union(hint, args)
    if origin is tuple:
        return _tuple(hint, args)
    if isinstance(hint, type) and is_dataclass(hint):
        return _dataclass(hint)
    if isinstance(hint, type) and issubclass(hint, Enum):
        return hint
    if hint in (bool, int, str):
        return _plain(hint)
    return _refused(hint)


def _union(hint: Any, args: tuple[Any, ...]) -> Reader:
    kinds = [a for a in args if a is not NoneType]
    nullable = NoneType in args
    inner = _reader(kinds[0]) if len(kinds) == 1 else None

    def read(data: object) -> object:
        if data is None and nullable:
            return None
        if inner is None:
            raise ValueError(f"no stored form for {hint}")
        return inner(data)
    return read


def _tuple(hint: Any, args: tuple[Any, ...]) -> Reader:
    if len(args) == 2 and args[1] is Ellipsis:
        item = _reader(args[0])
        return lambda data: tuple(item(d) for d in _list(data))
    items = [_reader(a) for a in args]

    def read(data: object) -> object:
        found = _list(data)
        if len(found) != len(items):
            raise ValueError(f"{len(found)} items for {hint}")
        return tuple(r(d) for r, d in zip(items, found))
    return read


def _dataclass(hint: type) -> Reader:
    names = {f.name for f in fields(hint)}
    hints = get_type_hints(hint)
    readers = {name: _reader(hints[name]) for name in names}

    def read(data: object) -> object:
        found = _object(data)
        if set(found) != names:
            raise ValueError(f"fields {sorted(found)} for {hint.__name__}")
        return hint(**{name: readers[name](value) for name, value in found.items()})
    return read


def _plain(hint: type) -> Reader:
    def read(data: object) -> object:
        if isinstance(data, hint) and not (hint is int and isinstance(data, bool)):
            return data
        raise ValueError(f"{type(data).__name__} for {hint}")
    return read


def _refused(hint: Any) -> Reader:
    def read(data: object) -> object:
        raise ValueError(f"{type(data).__name__} for {hint}")
    return read


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _is_list(data: object) -> TypeGuard[list[object]]:
    return isinstance(data, list)


def _is_object(data: object) -> TypeGuard[dict[str, object]]:
    return isinstance(data, dict)


def _list(data: object) -> list[object]:
    if not _is_list(data):
        raise ValueError(f"{type(data).__name__} for a list")
    return data


def _object(data: object) -> dict[str, object]:
    if not _is_object(data):
        raise ValueError(f"{type(data).__name__} for an object")
    return data
