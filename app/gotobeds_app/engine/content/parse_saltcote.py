"""Reads `saltcote.json` (format: `model_saltcote.py`)."""

from typing import Any

from ..fields import at, count, faults_as, listed, obj, text, unique
from .error import ContentFormatError, source
from .model_saltcote import Child, Saltcote
from .parse_visits import when_from_data


def _child(data: Any, where: str) -> Child:
    o = obj(data, where, ("id", "stands", "source"), ("home",))
    home = text(o["home"], at(where, "home")) if "home" in o else None
    return Child(text(o["id"], at(where, "id")), when_from_data(o["stands"], at(where, "stands")), source(o, where), home)


@faults_as(ContentFormatError)
def saltcote_from_data(data: Any, where: str = "") -> Saltcote:
    o = obj(data, where, ("day", "base", "always", "children", "source"))
    cw = at(where, "children")
    children = tuple(_child(c, f"{cw}[{i}]") for i, c in enumerate(listed(o["children"], cw)))
    unique([c.id for c in children], cw)
    return Saltcote(count(o["day"], at(where, "day")), count(o["base"], at(where, "base"), 0),
                    count(o["always"], at(where, "always")), children, source(o, where))
