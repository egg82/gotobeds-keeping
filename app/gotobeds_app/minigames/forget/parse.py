"""The forgetting case format: a JSON-shaped dict in, a `Case` out. Unknown and missing fields are refused at every
level.

```
{"id": str,
 "herbs":    [{"id": str, "short": str, "kind": "reed" | "myrtle" | "moss", "rule": str,
               "at": {"x": number, "y": number},    # where its card sits (`layout.py`)
               "memory": str,                       # a forgetting's herb: what the herb holds
               "effect": str,                       # a smoke's herb: what its smoke does
               "icon": str,                         # optional: the icon it is drawn with, else its kind's
               "ingredient": str,                   # optional: the herb-bed ingredient binding it spends
               "catches_from": herb id,             # required for myrtle (null: lit by hand only), refused otherwise
               "passes_to": herb id}, ...],         # optional, myrtle only
 "ties":     [{"id": str, "herbs": [herb id, herb id]}, ...],
 "burn":     [herb id, ...],                        # at least one, none of them moss
 "spare":    [herb id, ...],                        # not in burn
 "wish":     herb id,                               # optional: not moss, not in burn or spare
 "outcomes": {"done": outcome id} | {"wish_kept": outcome id, "wish_lost": outcome id},
 "guide":    {...},                                 # optional: the guided First (`guide.py`)
 "herbs_from": "shop" | "asker",                   # optional, default "shop": who supplies the herbs (`Case.binds`)
 "named": str}                                      # optional: what a promise to forget it says after "forgetting"
```
Ids are non-empty strings, unique within their list; a bundle holds 2 to `MAX_HERBS` herbs. Besides the shared codes
(`..ring.fields.CaseFormatError`): `not_a_memory` for a herb that can burn with neither `memory` nor `effect` (each herb
burnt in a forgetting costs the worker one memory of their own, so every herb that can burn there must be one of the
asker's; in a smoke it must have an effect), `bad_value` at `.effect` for a herb with both, `mixed_readings` at `herbs` for
a case whose herbs read some as memories and some as effects (a case is a forgetting or a smoke, never both), `bad_value` at
`spare` for a smoke that neither spares one herb nor names a wish, or spares more than one, and at `wish` for a smoke that
spares a herb and names a wish too (a smoke spares one herb or names one wish), `too_long` for a `short` over
`layout.SHORT_MOST` letters, `out_of_range` for a herb whose card does not sit wholly inside the bundle, `overlap` for
two cards sharing ground at the narrowest width, `never_burns` for moss in `burn` or as the `wish`, `not_tied` for a
myrtle's `catches_from` or `passes_to` with no tie to it, `self_tie` for a tie binding a herb to itself, and `bad_value`
for a herb in both `burn` and `spare`, or a wish in either. Whether `ingredient` names a herb-bed ingredient is the content
checks' question, not the format's.
"""
from typing import Any

from ..ring.fields import CaseFormatError, choice, mapping, obj, rows, text, unique
from . import layout
from .guide import guide_from_data
from .model import HERBS_FROM, KINDS, Case, Herb, HerbsFrom, Kind, Tie

MAX_HERBS = 9
TOP = ("id", "herbs", "ties", "burn", "spare", "outcomes")


def _kind(value: str) -> Kind:
    for k in ("reed", "myrtle", "moss"):
        if value == k:
            return k
    raise ValueError(value)


def _number(data: Any, w: str) -> float:
    if isinstance(data, bool) or not isinstance(data, int | float):
        raise CaseFormatError(w, "bad_type")
    return float(data)


def _spot(data: Any, w: str) -> tuple[float, float]:
    r = obj(data, w, ("x", "y"))
    at = (_number(r["x"], w + ".x"), _number(r["y"], w + ".y"))
    if not layout.inside(at):
        raise CaseFormatError(w, "out_of_range")
    return at


def _herb(row: Any, w: str, ids: list[str]) -> Herb:
    r = obj(row, w, ("id", "short", "kind", "rule", "at"), ("memory", "effect", "icon", "catches_from", "passes_to", "ingredient"))
    kind = _kind(choice(r["kind"], w + ".kind", KINDS))
    if kind != "moss" and "memory" not in r and "effect" not in r:
        raise CaseFormatError(w + ".memory", "not_a_memory")
    if "memory" in r and "effect" in r:
        raise CaseFormatError(w + ".effect", "bad_value")
    ends: dict[str, str | None] = {"catches_from": None, "passes_to": None}
    for end in ends:
        if end in r and kind != "myrtle":
            raise CaseFormatError(f"{w}.{end}", "unknown_field")
        if end in r and not (end == "catches_from" and r[end] is None):
            ends[end] = text(r[end], f"{w}.{end}")
            if ends[end] not in ids:
                raise CaseFormatError(f"{w}.{end}", "unknown_id")
    if kind == "myrtle" and "catches_from" not in r:
        raise CaseFormatError(w + ".catches_from", "missing_field")
    memory = text(r["memory"], w + ".memory") if "memory" in r else None
    effect = text(r["effect"], w + ".effect") if "effect" in r else None
    icon = text(r["icon"], w + ".icon") if "icon" in r else None
    ingredient = text(r["ingredient"], w + ".ingredient") if "ingredient" in r else None
    short = text(r["short"], w + ".short")
    if len(short) > layout.SHORT_MOST:
        raise CaseFormatError(w + ".short", "too_long")
    return Herb(text(r["id"], w + ".id"), short, memory, effect, icon, kind, ends["catches_from"],
                ends["passes_to"], text(r["rule"], w + ".rule"), _spot(r["at"], w + ".at"), ingredient)


def _check_readings(herbs: tuple[Herb, ...], spare: tuple[str, ...], wish: str | None) -> None:
    """A case is a forgetting (memories) or a smoke (effects); a smoke spares one herb or names one wish, never both."""
    smoke = any(h.effect is not None for h in herbs)
    if smoke and any(h.memory is not None for h in herbs):
        raise CaseFormatError("herbs", "mixed_readings")
    if smoke and spare and wish is not None:
        raise CaseFormatError("wish", "bad_value")
    if smoke and len(spare) + (wish is not None) != 1:
        raise CaseFormatError("spare", "bad_value")


def _check_apart(herbs: tuple[Herb, ...]) -> None:
    width = min(layout.WIDTHS.values())
    for i, a in enumerate(herbs):
        for b in herbs[:i]:
            if layout.overlap(a.at, b.at, width):
                raise CaseFormatError(f"herbs[{i}].at", "overlap")


def _tie(row: Any, w: str, ids: list[str]) -> Tie:
    r = obj(row, w, ("id", "herbs"))
    ends = rows(r["herbs"], w + ".herbs")
    if len(ends) != 2:
        raise CaseFormatError(w + ".herbs", "too_few" if len(ends) < 2 else "too_many")
    a, b = (text(e, f"{w}.herbs[{i}]") for i, e in enumerate(ends))
    for i, e in enumerate((a, b)):
        if e not in ids:
            raise CaseFormatError(f"{w}.herbs[{i}]", "unknown_id")
    if a == b:
        raise CaseFormatError(w + ".herbs", "self_tie")
    return Tie(text(r["id"], w + ".id"), (a, b))


def _ids(data: Any, w: str, herbs: tuple[Herb, ...], burnable: bool) -> tuple[str, ...]:
    out = tuple(text(x, f"{w}[{i}]") for i, x in enumerate(rows(data, w)))
    for i, x in enumerate(out):
        found = next((h for h in herbs if h.id == x), None)
        if found is None:
            raise CaseFormatError(f"{w}[{i}]", "unknown_id")
        if burnable and found.kind == "moss":
            raise CaseFormatError(f"{w}[{i}]", "never_burns")
    unique(list(out), w)
    return out


def _check_tied(herbs: tuple[Herb, ...], ties: tuple[Tie, ...]) -> None:
    pairs = {frozenset(t.herbs) for t in ties}
    if len(pairs) != len(ties):
        raise CaseFormatError("ties", "duplicate_id")
    for i, h in enumerate(herbs):
        for end, other in (("catches_from", h.catches_from), ("passes_to", h.passes_to)):
            if other is not None and frozenset((h.id, other)) not in pairs:
                raise CaseFormatError(f"herbs[{i}].{end}", "not_tied")


def _wish(top: Any, herbs: tuple[Herb, ...], burn: tuple[str, ...], spare: tuple[str, ...]) -> str | None:
    if "wish" not in top:
        return None
    wish = _ids([top["wish"]], "wish", herbs, True)[0]
    if wish in burn or wish in spare:
        raise CaseFormatError("wish", "bad_value")
    return wish


def _outcomes(data: Any, wish: str | None) -> dict[str, str]:
    m = mapping(data, "outcomes")
    keys = ("wish_kept", "wish_lost") if wish is not None else ("done",)
    obj(m, "outcomes", keys)
    return {k: text(m[k], f"outcomes.{k}") for k in keys}


def case_from_data(data: Any) -> Case:
    """The `Case` that `data` describes, or `CaseFormatError`."""
    top = obj(data, "", TOP, ("wish", "guide", "herbs_from", "named"))
    given = rows(top["herbs"], "herbs")
    if len(given) < 2:
        raise CaseFormatError("herbs", "too_few")
    if len(given) > MAX_HERBS:
        raise CaseFormatError("herbs", "too_many")
    ids = [text(mapping(h, f"herbs[{i}]").get("id"), f"herbs[{i}].id") for i, h in enumerate(given)]
    unique(ids, "herbs")
    herbs = tuple(_herb(row, f"herbs[{i}]", ids) for i, row in enumerate(given))
    _check_apart(herbs)
    ties = tuple(_tie(row, f"ties[{i}]", ids) for i, row in enumerate(rows(top["ties"], "ties")))
    if not ties:
        raise CaseFormatError("ties", "too_few")
    unique([t.id for t in ties], "ties")
    _check_tied(herbs, ties)
    burn = _ids(top["burn"], "burn", herbs, True)
    if not burn:
        raise CaseFormatError("burn", "too_few")
    spare = _ids(top["spare"], "spare", herbs, False)
    if any(s in burn for s in spare):
        raise CaseFormatError("spare", "bad_value")
    wish = _wish(top, herbs, burn, spare)
    _check_readings(herbs, spare, wish)
    guide = guide_from_data(top["guide"], ids, [t.id for t in ties]) if "guide" in top else None
    herbs_from: HerbsFrom = "asker" if "herbs_from" in top and choice(top["herbs_from"], "herbs_from", HERBS_FROM) == "asker" else "shop"
    return Case(text(top["id"], "id"), herbs, ties, burn, spare, wish, _outcomes(top["outcomes"], wish), guide, herbs_from,
                text(top["named"], "named") if "named" in top else None)
