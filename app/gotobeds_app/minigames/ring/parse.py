"""The case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every level.

```
{"id": str,
 "places":   int,                                   # 2 to MAX_PLACES
 "charms":   [{"id": str, "name": str, "kind": "name" | "hold" | "free" | "root" | "lead", "rule": str,
               "names": subject id,                 # required for kind "name", refused otherwise
               "asks": bool}, ...],                 # optional, kind "name" only; false when absent
 "subjects": [{"id": str, "name": str,
               "kind": "harm" | "villager" | "animal" | "thing"}, ...],   # kind optional, "thing" when absent
 "goal":     subject id,
 "holds":    {"fast" | "asked": outcome id},        # at least one
 "guide":    {...},                                 # optional: the guided First (`guide.py`)
 "thread":   "#rrggbb"}                             # optional: the colour a daylight knot's thread is drawn in
```
Ids are non-empty strings, unique within their list; a case offers at least as many charms as places and at most
`MAX_CHARMS`."""
import re
from collections.abc import Mapping
from typing import Any

from .fields import CaseFormatError, choice, count, mapping, obj, rows, text, unique
from .guide import guide_from_data
from .model import HOLDING, KINDS, SUBJECT_KINDS, Case, Charm, Kind, Subject

MAX_PLACES = 7
MAX_CHARMS = 8
TOP = ("id", "places", "charms", "subjects", "goal", "holds")


def _kind(value: str) -> Kind:
    for k in ("name", "hold", "free", "root", "lead"):
        if value == k:
            return k
    raise ValueError(value)


def charm_from(row: Any, w: str, subjects: list[str]) -> Charm:
    r = obj(row, w, ("id", "name", "kind", "rule"), ("names", "asks"))
    kind = _kind(choice(r["kind"], w + ".kind", KINDS))
    if kind != "name":
        for extra in ("names", "asks"):
            if extra in r:
                raise CaseFormatError(f"{w}.{extra}", "unknown_field")
        return Charm(text(r["id"], w + ".id"), text(r["name"], w + ".name"), kind, None, False, text(r["rule"], w + ".rule"))
    if "names" not in r:
        raise CaseFormatError(w + ".names", "missing_field")
    names = text(r["names"], w + ".names")
    if names not in subjects:
        raise CaseFormatError(w + ".names", "unknown_id")
    asks = r.get("asks", False)
    if not isinstance(asks, bool):
        raise CaseFormatError(w + ".asks", "bad_type")
    return Charm(text(r["id"], w + ".id"), text(r["name"], w + ".name"), kind, names, asks, text(r["rule"], w + ".rule"))


def _charms(data: Any, places: int, subjects: list[str]) -> tuple[Charm, ...]:
    given = rows(data, "charms")
    if len(given) < places:
        raise CaseFormatError("charms", "too_few")
    if len(given) > MAX_CHARMS:
        raise CaseFormatError("charms", "too_many")
    out = tuple(charm_from(row, f"charms[{i}]", subjects) for i, row in enumerate(given))
    unique([c.id for c in out], "charms")
    return out


def subjects_from(data: Any) -> tuple[Subject, ...]:
    given = rows(data, "subjects")
    if not given:
        raise CaseFormatError("subjects", "too_few")
    out: list[Subject] = []
    for i, row in enumerate(given):
        w = f"subjects[{i}]"
        r = obj(row, w, ("id", "name"), ("kind",))
        out.append(Subject(text(r["id"], w + ".id"), text(r["name"], w + ".name"),
                           choice(r["kind"], w + ".kind", SUBJECT_KINDS) if "kind" in r else "thing"))
    unique([s.id for s in out], "subjects")
    return tuple(out)


def _holds(data: Any) -> dict[str, str]:
    given = mapping(data, "holds")
    if not given:
        raise CaseFormatError("holds", "too_few")
    for verdict in given:
        choice(verdict, f"holds.{verdict}", HOLDING)
    return {v: text(given[v], f"holds.{v}") for v in given}


def _thread(top: Mapping[str, Any]) -> str | None:
    if "thread" not in top:
        return None
    colour = text(top["thread"], "thread")
    if re.fullmatch(r"#[0-9a-f]{6}", colour) is None:
        raise CaseFormatError("thread", "bad_value")
    return colour


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = obj(data, "", TOP, ("guide", "thread"))
    places = count(top["places"], "places", 2, MAX_PLACES)
    subjects = subjects_from(top["subjects"])
    sids = [s.id for s in subjects]
    charms = _charms(top["charms"], places, sids)
    goal = text(top["goal"], "goal")
    if goal not in sids:
        raise CaseFormatError("goal", "unknown_id")
    guide = guide_from_data(top["guide"], [c.id for c in charms], sids) if "guide" in top else None
    return Case(text(top["id"], "id"), places, charms, subjects, goal, _holds(top["holds"]), guide, _thread(top))
