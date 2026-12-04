"""The shape of a type's stored form as one canonical text, and its hash: what `state_from_wire` accepts. Fields count by
name, not by order, since the stored form is a JSON object; an enum counts by its values, which are what is stored."""
from dataclasses import fields, is_dataclass
from enum import Enum
from hashlib import sha256
from types import NoneType, UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints


def shape(hint: Any) -> str:
    origin, args = get_origin(hint), get_args(hint)
    if origin in (Union, UnionType):
        return "(" + "|".join(sorted(shape(a) for a in args)) + ")"
    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return f"[{shape(args[0])}...]"
        return "[" + ",".join(shape(a) for a in args) + "]"
    if isinstance(hint, type) and is_dataclass(hint):
        hints = get_type_hints(hint)
        return "{" + ",".join(f"{f.name}:{shape(hints[f.name])}" for f in sorted(fields(hint), key=lambda f: f.name)) + "}"
    if isinstance(hint, type) and issubclass(hint, Enum):
        return "enum(" + ",".join(sorted(repr(m.value) for m in hint)) + ")"
    if hint is NoneType:
        return "null"
    if hint in (bool, int, str):
        return hint.__name__
    raise ValueError(f"no stored form for {hint}")


def schema_hash(hint: Any) -> str:
    return sha256(shape(hint).encode()).hexdigest()[:16]
