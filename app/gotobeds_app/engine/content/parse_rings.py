"""The parser for rings: the keepings in place that hang on the back-room wall."""

from datetime import date
from typing import Any

from ..fields import Fault, at, faults_as, flag, obj, text, texts
from .error import ContentFormatError, source
from .model import Ring


def _month_day(data: Any, where: str) -> tuple[int, int]:
    md = text(data, where)
    try:
        parsed = date.fromisoformat(f"2025-{md}")  # 2025 is no leap year, so 02-29 is refused
    except ValueError:
        raise Fault(where, "bad_value") from None
    if len(md) != 5:
        raise Fault(where, "bad_value")
    return parsed.month, parsed.day


@faults_as(ContentFormatError)
def ring_from_data(data: Any, where: str = "") -> Ring:
    o = obj(data, where, ("id", "name", "villager", "holders", "source"), ("threading", "due", "calling_back"))
    threading = text(o["threading"], at(where, "threading")) if "threading" in o else None
    due = _month_day(o["due"], at(where, "due")) if "due" in o else None
    calling_back = flag(o["calling_back"], at(where, "calling_back")) if "calling_back" in o else False
    return Ring(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")),
                text(o["villager"], at(where, "villager")), threading, due,
                texts(o["holders"], at(where, "holders"), 1), source(o, where), calling_back)
