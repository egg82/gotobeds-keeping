"""Reads `story/endings.json` (format: `model_endings.py`)."""

from typing import Any

from ..fields import Fault, at, choice, count, faults_as, listed, obj, text, texts, unique
from .error import ContentFormatError, source
from .model_endings import ENDING_KINDS, FICTIONS, PATRONS_OF_KIND, EbbaMove, EndingType, Endings
from .model_when import When
from .parse_visits import when_from_data


def _move(data: Any, where: str) -> EbbaMove | None:
    if data is None:
        return None
    o = obj(data, where, ("day", "post"))
    post = None if o["post"] is None else count(o["post"], at(where, "post"), 0)
    return EbbaMove(count(o["day"], at(where, "day")), post)


def _ending(data: Any, where: str) -> EndingType:
    o = obj(data, where, ("id", "kind", "patrons", "ebba", "source"), ("finished", "unfinished", "scenes", "fiction", "card", "when",
                                                                         "reach"))
    kind = choice(o["kind"], at(where, "kind"), ENDING_KINDS)
    patrons = texts(o["patrons"], at(where, "patrons"))
    if len(patrons) != PATRONS_OF_KIND[kind] or len(set(patrons)) != len(patrons):
        raise Fault(at(where, "patrons"), "bad_value")
    ways = {k: texts(o[k], at(where, k), 1) if k in o else () for k in ("finished", "unfinished")}
    for k, named in ways.items():
        if named and (kind != "mix" or not set(named) <= set(patrons)):
            raise Fault(at(where, k), "bad_value")
    if ("scenes" in o) != (kind == "marsh"):
        raise Fault(at(where, "scenes"), "bad_value")
    scenes = texts(o["scenes"], at(where, "scenes"), 1) if "scenes" in o else ()
    if "card" in o and kind == "marsh":
        raise Fault(at(where, "card"), "bad_value")
    named = texts(o["fiction"], at(where, "fiction"), 1) if "fiction" in o else ()
    fiction = tuple(choice(f, at(where, "fiction"), FICTIONS) for f in named)
    if len(set(fiction)) != len(fiction):
        raise Fault(at(where, "fiction"), "bad_value")
    return EndingType(text(o["id"], at(where, "id")), kind, patrons, source(o, where), ways["finished"], ways["unfinished"],
                      fiction=fiction, scenes=scenes, ebba=_move(o["ebba"], at(where, "ebba")),
                      card=text(o["card"], at(where, "card")) if "card" in o else None,
                      when=_when(o["when"], at(where, "when"), kind) if "when" in o else None,
                      reach=_percent(o.get("reach"), at(where, "reach")))


def _percent(data: Any, where: str) -> int | None:
    return None if data is None else count(data, where, 0, 100)


def _when(data: Any, where: str, kind: str) -> When:
    when = when_from_data(data, where)
    if kind != "mix" or any(c.beat is None for c in when.conditions):
        raise Fault(where, "bad_value")
    return when


@faults_as(ContentFormatError)
def endings_from_data(data: Any, where: str = "") -> Endings:
    o = obj(data, where, ("day", "endings", "source"), ("light_reach",))
    ew = at(where, "endings")
    endings = tuple(_ending(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["endings"], ew)))
    unique([e.id for e in endings], ew)
    return Endings(count(o["day"], at(where, "day")), endings, source(o, where),
                   _percent(o.get("light_reach"), at(where, "light_reach")))
