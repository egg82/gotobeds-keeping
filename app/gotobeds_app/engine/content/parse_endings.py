"""Reads `story/endings.json` (format: `model_endings.py`)."""

from typing import Any

from ..fields import Fault, at, choice, count, faults_as, listed, obj, text, texts, unique
from .error import ContentFormatError, source
from .model_endings import ENDING_KINDS, PATRONS_OF_KIND, EndingType, Endings


def _ending(data: Any, where: str) -> EndingType:
    o = obj(data, where, ("id", "kind", "patrons", "source"))
    kind = choice(o["kind"], at(where, "kind"), ENDING_KINDS)
    patrons = texts(o["patrons"], at(where, "patrons"))
    if len(patrons) != PATRONS_OF_KIND[kind] or len(set(patrons)) != len(patrons):
        raise Fault(at(where, "patrons"), "bad_value")
    return EndingType(text(o["id"], at(where, "id")), kind, patrons, source(o, where))


@faults_as(ContentFormatError)
def endings_from_data(data: Any, where: str = "") -> Endings:
    o = obj(data, where, ("day", "endings", "source"))
    ew = at(where, "endings")
    endings = tuple(_ending(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["endings"], ew)))
    unique([e.id for e in endings], ew)
    return Endings(count(o["day"], at(where, "day")), endings, source(o, where))
