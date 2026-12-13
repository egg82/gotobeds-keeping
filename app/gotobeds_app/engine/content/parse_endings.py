"""Reads `story/endings.json` (format: `model_endings.py`)."""

from typing import Any

from ..fields import Fault, at, choice, count, faults_as, flag, listed, obj, text, texts, unique
from .error import ContentFormatError, source
from .model_endings import (ENDING_KINDS, FICTIONS, FIGURES, MOST_EPILOGUE, PATRONS_OF_KIND, POOL_KINDS, Close, CloseGroup, Coming,
                            EndingType, Endings, Fate, Stand)
from .model_when import When
from .kinds.when_data import when_from_data
from .kinds.news_data import news_candidates


def _figures(data: Any, where: str) -> tuple[Stand, ...]:
    out: list[Stand] = []
    for i, f in enumerate(listed(data, where)):
        here = f"{where}[{i}]"
        o = obj(f, here, ("who", "day", "post"))
        post = None if o["post"] is None else count(o["post"], at(here, "post"), 0)
        day = None if o["day"] is None else count(o["day"], at(here, "day"))
        out.append(Stand(choice(o["who"], at(here, "who"), FIGURES), day, post))
    if len({f.who for f in out}) != len(out):
        raise Fault(where, "bad_value")
    return tuple(out)


def _ending(data: Any, where: str) -> EndingType:
    o = obj(data, where, ("id", "kind", "patrons", "figures", "source"), ("finished", "unfinished", "scenes", "fiction", "card", "when",
                                                                          "reach", "exempt", "fates", "name", "closing", "end_card"))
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
    if ("fates" in o) != (kind == "everyone_else"):
        raise Fault(at(where, "fates"), "missing_field" if kind == "everyone_else" else "bad_value")
    exempt = flag(o["exempt"], at(where, "exempt")) if "exempt" in o else False
    reach = _percent(o.get("reach"), at(where, "reach"))
    if exempt and reach is not None:
        raise Fault(at(where, "reach"), "bad_value")
    return EndingType(text(o["id"], at(where, "id")), kind, patrons, source(o, where), ways["finished"], ways["unfinished"],
                      fiction=fiction, scenes=scenes, figures=_figures(o["figures"], at(where, "figures")),
                      card=text(o["card"], at(where, "card")) if "card" in o else None,
                      when=_when(o["when"], at(where, "when"), kind) if "when" in o else None,
                      reach=reach, exempt=exempt, name=text(o["name"], at(where, "name")) if "name" in o else None,
                      closing=texts(o["closing"], at(where, "closing"), 1) if "closing" in o else (),
                      end_card=news_candidates(o["end_card"], at(where, "end_card")) if "end_card" in o else (),
                      fates=tuple(_fate(f, f"{at(where, 'fates')}[{i}]") for i, f in enumerate(listed(o.get("fates", []), at(where, "fates")))))


def _percent(data: Any, where: str) -> int | None:
    return None if data is None else count(data, where, 0, 100)


def _beats(data: Any, where: str) -> When:
    when = when_from_data(data, where)
    if any(c.beat is None and c.ring is None for c in when.conditions):
        raise Fault(where, "bad_value")
    return when


def _when(data: Any, where: str, kind: str) -> When:
    if kind != "mix":
        raise Fault(where, "bad_value")
    return _beats(data, where)


def _fate(data: Any, where: str) -> Fate:
    o = obj(data, where, ("patron",), ("not_by",))
    not_by = texts(o["not_by"], at(where, "not_by"), 1) if "not_by" in o else ()
    return Fate(text(o["patron"], at(where, "patron")), not_by)


def _groups(data: Any, where: str, pool: bool = False) -> tuple[CloseGroup, ...]:
    out: list[CloseGroup] = []
    for i, g in enumerate(listed(data, where, 1)):
        here = f"{where}[{i}]"
        o = obj(g, here, ("scenes", "kind") if pool else ("scenes",), ("skip",))
        kind = text(o["kind"], at(here, "kind")) if pool else None
        if kind is not None and kind not in POOL_KINDS:
            raise Fault(at(here, "kind"), "bad_value")
        out.append(CloseGroup(texts(o["scenes"], at(here, "scenes"), 1), texts(o["skip"], at(here, "skip"), 1) if "skip" in o else (), kind))
    return tuple(out)


def _close(data: Any, where: str) -> Close:
    o = obj(data, where, ("finale", "most", "pool"))
    return Close(_groups(o["finale"], at(where, "finale")), count(o["most"], at(where, "most"), 1, MOST_EPILOGUE),
                 _groups(o["pool"], at(where, "pool"), True))


def _coming(data: Any, where: str) -> Coming:
    o = obj(data, where, ("line", "days"))
    return Coming(text(o["line"], at(where, "line")), count(o["days"], at(where, "days")))


@faults_as(ContentFormatError)
def endings_from_data(data: Any, where: str = "") -> Endings:
    o = obj(data, where, ("day", "endings", "source"), ("light_reach", "close", "coming"))
    ew = at(where, "endings")
    endings = tuple(_ending(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["endings"], ew)))
    unique([e.id for e in endings], ew)
    return Endings(count(o["day"], at(where, "day")), endings, source(o, where),
                   _percent(o.get("light_reach"), at(where, "light_reach")),
                   _close(o["close"], at(where, "close")) if "close" in o else None,
                   _coming(o["coming"], at(where, "coming")) if "coming" in o else None)
