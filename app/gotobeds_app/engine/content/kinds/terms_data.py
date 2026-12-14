"""A reply's `pays` and `terms` as the engine's values."""
from typing import Any

from ...fields import Fault, at, choice, count, listed, mapping, obj, text, texts
from ..model import Term


def pays_from_data(data: Any, where: str) -> tuple[tuple[str, int], ...]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return tuple((text(k, at(where, str(k))), count(v, at(where, str(k)))) for k, v in o.items())


TERM_KINDS = ("rarity", "secret", "nothing")


def _term(data: Any, where: str) -> Term:
    t = obj(data, where, ("id", "kind", "name", "line"), ("brings", "trust"))
    kind = choice(t["kind"], at(where, "kind"), TERM_KINDS)
    if (kind == "rarity") != ("brings" in t):
        raise Fault(at(where, "brings"), "missing_field" if kind == "rarity" else "unknown_field")
    return Term(text(t["id"], at(where, "id")), kind, text(t["name"], at(where, "name")), text(t["line"], at(where, "line")),
                pays_from_data(t["brings"], at(where, "brings")) if "brings" in t else (),
                texts(t["trust"], at(where, "trust"), 1) if "trust" in t else ())


def terms_from_data(data: Any, where: str) -> tuple[Term, ...]:
    out = tuple(_term(v, f"{where}[{i}]") for i, v in enumerate(listed(data, where, 2)))
    if len({t.id for t in out}) < len(out) or sum(t.kind == "nothing" for t in out) != 1:
        raise Fault(where, "bad_value")
    return out
