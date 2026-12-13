"""The witch bottle case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every
level, with the ring cases' field checks (`..ring.fields`).

```
{"id": str,
 "items":    [{"id": str, "name": str, "rule": str,
               "kind": "call" | "narrow" | "turn_back" | "gentle" | "reach" | "block",
               "calls": [subject id, ...],          # required for call and narrow (at least one), refused otherwise
               "ingredient": str}, ...],            # optional: the stock item a sealed bottle uses up for it
 "subjects": [{"id": str, "name": str, "living": bool, "fen": bool,
               "kind": "harm" | "villager" | "animal" | "thing"}, ...],   # kind optional, "thing" when absent
 "goal":     {"comes": [subject id, ...], "gentle": bool},   # at least one subject, each once
 "layers":   int,                                   # the bottle's ceiling: 1 (more than `laid`) to the number of items
 "outcome":  str,
 "laid":     [item id, ...],                        # optional: layers already in the bottle, bottom first
 "side":     {"subject": subject id, "outcome": str},   # optional: a worse bottle catching the goal and the subject too
 "guide":    {...}}                                 # optional: the guided First (`guide.py`)
```
`laid` names items of the case, each once; the player cannot take them out and they count toward `layers`, which must
leave room for at least one more. A `side`'s subject is not in the goal (`side.subject`, `bad_value`) and its outcome is
not the case's (`side.outcome`, `same_outcome`). Ids are non-empty strings, unique within their list; a case offers from 1 to `MAX_ITEMS` items. Whether an
`ingredient` names a real one is the content checks' question, not the format's."""
from typing import Any

from ..ring.fields import CaseFormatError, choice, count, obj, rows, text, unique
from .guide import guide_from_data
from .model import KINDS, NAMING, SUBJECT_KINDS, Case, Goal, Item, Kind, Side, Subject

MAX_ITEMS = 7
"""Every bottle of every size is read by the solver: 7 items is 13,699 bottles."""
TOP = ("id", "items", "subjects", "goal", "layers", "outcome")


def _kind(value: str) -> Kind:
    for k in ("call", "narrow", "turn_back", "gentle", "reach", "block"):
        if value == k:
            return k
    raise ValueError(value)


def _flag(data: Any, where: str) -> bool:
    if not isinstance(data, bool):
        raise CaseFormatError(where, "bad_type")
    return data


def _ids(data: Any, where: str, known: list[str]) -> tuple[str, ...]:
    out = tuple(text(x, f"{where}[{i}]") for i, x in enumerate(rows(data, where)))
    if not out:
        raise CaseFormatError(where, "too_few")
    for i, x in enumerate(out):
        if x not in known:
            raise CaseFormatError(f"{where}[{i}]", "unknown_id")
    unique(list(out), where)
    return out


def _item(row: Any, w: str, subjects: list[str]) -> Item:
    r = obj(row, w, ("id", "name", "kind", "rule"), ("calls", "ingredient"))
    kind = _kind(choice(r["kind"], w + ".kind", KINDS))
    if kind in NAMING and "calls" not in r:
        raise CaseFormatError(w + ".calls", "missing_field")
    if kind not in NAMING and "calls" in r:
        raise CaseFormatError(w + ".calls", "unknown_field")
    calls = _ids(r["calls"], w + ".calls", subjects) if "calls" in r else ()
    ingredient = text(r["ingredient"], w + ".ingredient") if "ingredient" in r else None
    return Item(text(r["id"], w + ".id"), text(r["name"], w + ".name"), kind, calls, ingredient, text(r["rule"], w + ".rule"))


def _subjects(data: Any) -> tuple[Subject, ...]:
    given = rows(data, "subjects")
    if not given:
        raise CaseFormatError("subjects", "too_few")
    out: list[Subject] = []
    for i, row in enumerate(given):
        w = f"subjects[{i}]"
        r = obj(row, w, ("id", "name", "living", "fen"), ("kind",))
        out.append(Subject(text(r["id"], w + ".id"), text(r["name"], w + ".name"), _flag(r["living"], w + ".living"),
                           _flag(r["fen"], w + ".fen"),
                           choice(r["kind"], w + ".kind", SUBJECT_KINDS) if "kind" in r else "thing"))
    unique([s.id for s in out], "subjects")
    return tuple(out)


def _side(data: Any, sids: list[str], goal: Goal, outcome: str) -> Side:
    r = obj(data, "side", ("subject", "outcome"))
    subject = text(r["subject"], "side.subject")
    if subject not in sids:
        raise CaseFormatError("side.subject", "unknown_id")
    if subject in goal.comes:
        raise CaseFormatError("side.subject", "bad_value")
    side = text(r["outcome"], "side.outcome")
    if side == outcome:
        raise CaseFormatError("side.outcome", "same_outcome")
    return Side(subject, side)


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = obj(data, "", TOP, ("guide", "laid", "side"))
    subjects = _subjects(top["subjects"])
    sids = [s.id for s in subjects]
    given = rows(top["items"], "items")
    if not given:
        raise CaseFormatError("items", "too_few")
    if len(given) > MAX_ITEMS:
        raise CaseFormatError("items", "too_many")
    items = tuple(_item(row, f"items[{i}]", sids) for i, row in enumerate(given))
    unique([i.id for i in items], "items")
    g = obj(top["goal"], "goal", ("comes", "gentle"))
    goal = Goal(_ids(g["comes"], "goal.comes", sids), _flag(g["gentle"], "goal.gentle"))
    laid = _ids(top["laid"], "laid", [i.id for i in items]) if "laid" in top else ()
    layers = count(top["layers"], "layers", len(laid) + 1, len(items))
    guide = guide_from_data(top["guide"], [i.id for i in items], sids) if "guide" in top else None
    outcome = text(top["outcome"], "outcome")
    side = _side(top["side"], sids, goal, outcome) if "side" in top else None
    return Case(text(top["id"], "id"), items, subjects, goal, layers, outcome, guide, laid, side)
