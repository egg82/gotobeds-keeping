"""The parser for rings: the keepings in place that hang on the back-room wall."""

from typing import Any

from ..fields import at, faults_as, flag, month_day, obj, text, texts
from .error import ContentFormatError, source
from .model import Ring


@faults_as(ContentFormatError)
def ring_from_data(data: Any, where: str = "") -> Ring:
    o = obj(data, where, ("id", "name", "villager", "holders", "source"), ("threading", "due", "calling_back"))
    threading = text(o["threading"], at(where, "threading")) if "threading" in o else None
    due = month_day(o["due"], at(where, "due")) if "due" in o else None
    calling_back = flag(o["calling_back"], at(where, "calling_back")) if "calling_back" in o else False
    return Ring(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")),
                text(o["villager"], at(where, "villager")), threading, due,
                texts(o["holders"], at(where, "holders"), 1), source(o, where), calling_back)
