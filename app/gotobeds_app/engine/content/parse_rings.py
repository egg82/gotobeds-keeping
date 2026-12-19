"""The parser for rings: the keepings in place that hang on the back-room wall."""

from typing import Any

from ..fields import at, count, faults_as, flag, month_day, obj, text, texts
from .error import ContentFormatError, source
from .model_stock import Ring


@faults_as(ContentFormatError)
def ring_from_data(data: Any, where: str = "") -> Ring:
    o = obj(data, where, ("id", "name", "subject", "strip", "villager", "kept", "holders", "source"), ("threading", "due", "calling_back", "slack", "gives_way", "in_sentence"))
    kept = None if o["kept"] is None else text(o["kept"], at(where, "kept"))
    threading = text(o["threading"], at(where, "threading")) if "threading" in o else None
    due = month_day(o["due"], at(where, "due")) if "due" in o else None
    calling_back = flag(o["calling_back"], at(where, "calling_back")) if "calling_back" in o else False
    slack = count(o["slack"], at(where, "slack")) if "slack" in o else None
    gives_way = text(o["gives_way"], at(where, "gives_way")) if "gives_way" in o else None
    in_sentence = text(o["in_sentence"], at(where, "in_sentence")) if "in_sentence" in o else None
    return Ring(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), text(o["subject"], at(where, "subject")),
                text(o["strip"], at(where, "strip")),
                text(o["villager"], at(where, "villager")), kept, threading, due,
                texts(o["holders"], at(where, "holders"), 1), source(o, where), calling_back, slack, gives_way, in_sentence)
