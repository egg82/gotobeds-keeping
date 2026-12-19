"""The case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every level.

```
{"id": str,
 "features":   [{"id": str, "name": str, "ring"?: str, "family"?: str}, ...],
 "conditions": [{"id": str, "name": str, "ends": str, "has": {feature id: "yes" | "no" | "either"}}, ...],
 "remedies":   [{"id": str, "name": str, "outcome": str, "did"?: str, "said"?: str, "no_dose"?: true}, ...],
 "treats":     {condition id: [remedy id, ...]},
 "truth":      {feature id: "yes" | "no"},
 "dilemma"?:   true}
```
Ids and `outcome` are non-empty strings; ids are unique within their list (an `outcome` may repeat). `has` and `truth` name every
markable feature (every one without a `family`: a row naming a family is evidence only, never marked, so naming it there
is `unknown_id`), `treats` every condition, and nothing else; a case has 1 to `MAX_FEATURES` features and at least 2 conditions. `dilemma`, when present, is `true`
(`bad_value` otherwise): the case's truth leaves two conditions standing, both true. A remedy's `no_dose`, when present, is
`true` (`bad_value` otherwise): nothing is measured out when it is given."""
from collections.abc import Mapping
from typing import Any, TypeGuard

from .model import HAS_VALUES, MARKS, Case, Condition, Feature, Has, Mark, Remedy, has_of, mark_of

MAX_FEATURES = 10
MIN_CONDITIONS = 2


class CaseFormatError(ValueError):
    """The data is not a case. `where` is the path to the offending part (`conditions[1].has`), `reason` a code:
    `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `unknown_id`, `too_few`, `too_many`."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _obj(data: Any, where: str, fields: tuple[str, ...]) -> Mapping[str, Any]:
    if not _is_map(data):
        raise CaseFormatError(where, "bad_type")
    m = data
    for name in fields:
        if name not in m:
            raise CaseFormatError(f"{where}.{name}" if where else name, "missing_field")
    for name in m:
        if name not in fields:
            raise CaseFormatError(f"{where}.{name}" if where else str(name), "unknown_field")
    return m


def _text(data: Any, where: str) -> str:
    if not isinstance(data, str) or not data:
        raise CaseFormatError(where, "bad_type")
    return data


def _list(data: Any, where: str) -> list[Any]:
    if not _is_list(data):
        raise CaseFormatError(where, "bad_type")
    return data


def _unique(ids: list[str], where: str) -> None:
    if len(set(ids)) != len(ids):
        raise CaseFormatError(where, "duplicate_id")


def _keyed(data: Any, where: str, keys: list[str]) -> Mapping[str, Any]:
    """`data` as a mapping whose keys are exactly `keys`."""
    if not _is_map(data):
        raise CaseFormatError(where, "bad_type")
    m = data
    for k in keys:
        if k not in m:
            raise CaseFormatError(f"{where}.{k}", "missing_field")
    for k in m:
        if k not in keys:
            raise CaseFormatError(f"{where}.{k}", "unknown_id")
    return m


def _choice(data: Any, where: str, allowed: tuple[str, ...]) -> str:
    if not isinstance(data, str):
        raise CaseFormatError(where, "bad_type")
    if data not in allowed:
        raise CaseFormatError(where, "bad_value")
    return data


def _features(data: Any) -> tuple[Feature, ...]:
    rows = _list(data, "features")
    if not rows:
        raise CaseFormatError("features", "too_few")
    if len(rows) > MAX_FEATURES:
        raise CaseFormatError("features", "too_many")
    out: list[Any] = []
    for i, row in enumerate(rows):
        w = f"features[{i}]"
        r = _obj(row, w, ("id", "name", *(k for k in ("ring", "family") if _is_map(row) and k in row)))
        out.append(Feature(_text(r["id"], w + ".id"), _text(r["name"], w + ".name"),
                           _text(r["ring"], w + ".ring") if "ring" in r else None,
                           _text(r["family"], w + ".family") if "family" in r else None))
    _unique([f.id for f in out], "features")
    return tuple(out)


def _conditions(data: Any, feature_ids: list[str]) -> tuple[Condition, ...]:
    rows = _list(data, "conditions")
    if len(rows) < MIN_CONDITIONS:
        raise CaseFormatError("conditions", "too_few")
    out: list[Any] = []
    for i, row in enumerate(rows):
        w = f"conditions[{i}]"
        r = _obj(row, w, ("id", "name", "ends", "has"))
        has = _keyed(r["has"], w + ".has", feature_ids)
        shown: dict[str, Has] = {f: has_of(_choice(has[f], f"{w}.has.{f}", HAS_VALUES)) for f in feature_ids}
        out.append(Condition(_text(r["id"], w + ".id"), _text(r["name"], w + ".name"), _text(r["ends"], w + ".ends"), shown))
    _unique([c.id for c in out], "conditions")
    return tuple(out)


def _remedies(data: Any) -> tuple[Remedy, ...]:
    out: list[Any] = []
    for i, row in enumerate(_list(data, "remedies")):
        w = f"remedies[{i}]"
        r = _obj(row, w, ("id", "name", "outcome", *(k for k in ("did", "said", "no_dose") if _is_map(row) and k in row)))
        if "no_dose" in r and r["no_dose"] is not True:
            raise CaseFormatError(w + ".no_dose", "bad_value")
        out.append(Remedy(_text(r["id"], w + ".id"), _text(r["name"], w + ".name"), _text(r["outcome"], w + ".outcome"),
                          _text(r["did"], w + ".did") if "did" in r else None, _text(r["said"], w + ".said") if "said" in r else None,
                          "no_dose" in r))
    _unique([r.id for r in out], "remedies")
    return tuple(out)


def _treats(data: Any, condition_ids: list[str], remedy_ids: list[str]) -> dict[str, tuple[str, ...]]:
    given = _keyed(data, "treats", condition_ids)
    out: dict[str, tuple[str, ...]] = {}
    for c in condition_ids:
        ids = [_text(x, f"treats.{c}") for x in _list(given[c], f"treats.{c}")]
        if any(x not in remedy_ids for x in ids):
            raise CaseFormatError(f"treats.{c}", "unknown_id")
        _unique(ids, f"treats.{c}")
        out[c] = tuple(ids)
    return out


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = _obj(data, "", ("id", "features", "conditions", "remedies", "treats", "truth",
                          *(("dilemma",) if _is_map(data) and "dilemma" in data else ())))
    if "dilemma" in top and top["dilemma"] is not True:
        raise CaseFormatError("dilemma", "bad_value")
    features = _features(top["features"])
    fids = [f.id for f in features if f.markable]
    conditions = _conditions(top["conditions"], fids)
    remedies = _remedies(top["remedies"])
    treats = _treats(top["treats"], [c.id for c in conditions], [r.id for r in remedies])
    truth_in = _keyed(top["truth"], "truth", fids)
    truth: dict[str, Mark] = {f: mark_of(_choice(truth_in[f], f"truth.{f}", MARKS)) for f in fids}
    return Case(_text(top["id"], "id"), features, conditions, remedies, treats, truth, "dilemma" in top)
