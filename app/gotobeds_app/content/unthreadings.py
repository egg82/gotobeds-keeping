"""The content's releasing cases (`unthreadings.json`): each content ring's cord is written once, and every case that
releases from that ring opens it as it hangs now (docs/decisions/workings.md, "A releasing is paid in the morning it
sleeps through").

```
{"cords": [{"ring": ring id, "charms": [charm, ...], "subjects": [subject, ...]}, ...],
 "cases": [{"id": str, "ring": ring id, "frees": [...], "outcome": str, "guide": {...}?,
            "card": {"button": str, "title": str, "promise": str}?}, ...]}
```

A cord is the ring's whole charm list, round the cord from the top, and every subject its charms can name; a charm's
`of` names the subject whose visit it belongs to (`minigames.ring.unthread.case_from_data`). A case is
the unthreading case format (`minigames.ring.unthread.case_from_data`) without `charms`, `subjects` and `hours`: its
cord supplies the first two, and its hours are derived (`hanging`). A releasing on a ring that an earlier one let out
"like a hem" frees that one's subjects too, so its `frees` lists them; those already freed start settled.
A case that frees only part of its ring carries `card`, what the night card's button, the screen it opens and a promise of the work call
the part it lets out; a case that frees the whole ring carries none, and is named by the ring (`unthread_checks.py` holds both).

`ContentFormatError` at `unthreadings`, `unthreadings.cords[i]` or `unthreadings.cases[i]` plus the case format's path:
`missing_field` at `.ring`, `duplicate_id` at `unthreadings.cords[i].ring` or `unthreadings.cases[i].id`,
`missing_field`, `unknown_field` or `bad_type` at `unthreadings.cases[i].card`, `unknown_field` for `charms`, `subjects` or `hours` on a case, `unknown_id` at `unthreadings.cases[i].ring` for a ring
no cord is written for. The checks across kinds are `unthread_checks.py`."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import cache
from typing import Any, TypeGuard

from ..engine import ContentFormatError, LetOut
from ..minigames.ring import unthread

TOP = ("cords", "cases")
CORD = ("ring", "charms", "subjects")
CASE = ("ring", "id", "frees", "outcome", "guide", "card")
CARD = ("button", "title", "promise")


@dataclass(frozen=True)
class Unthreading:
    """Releasing case `case` from content ring `ring`, as the ring hangs before any releasing: the whole cord, nothing
    settled, and the fewest hours it needs. `card` names the part a partial one lets out."""
    ring: str
    case: unthread.Case
    card: LetOut | None = None


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


@cache
def hanging(case: unthread.Case, off: tuple[str, ...], settled: tuple[str, ...]) -> unthread.Case:
    """`case` opened on its ring as it hangs now: the charms in `off` gone from the cord, the subjects in `settled`
    freed by an earlier releasing (their charms gone with them), and `hours` the fewest charms a winning plan takes off
    from there (`unthread.fewest_hours`; every charm in play when none wins, which the checks report). The preview and
    the command both read the hours from here, so the shown number comes true. The case's own guide is kept only on the
    ring as first hung; a case with none that does not play in one tap on the ring as met gets the walk its solver gives
    (`unthread.walk`), which the page plays only while no releasing's board has shown (`engine.board_shown`)."""
    fresh = not off and not settled
    opened = replace(case, gone=tuple(c.id for c in case.charms if c.id in off),
                     settled=tuple(s.id for s in case.subjects if s.id in settled),
                     hours=len(case.charms), guide=case.guide if fresh else None)
    opened = replace(opened, hours=unthread.fewest_hours(opened) or max(len(opened.live), 1))
    if opened.guide is None and unthread.one_tap(opened) is None:
        return replace(opened, guide=unthread.walk(opened))
    return opened


def _fields(entry: Any, w: str, allowed: tuple[str, ...]) -> Mapping[str, Any]:
    if not _is_map(entry):
        raise ContentFormatError(w, "bad_type")
    for name in entry:
        if name not in allowed:
            raise ContentFormatError(f"{w}.{name}", "unknown_field")
    ring = entry.get("ring")
    if not isinstance(ring, str) or not ring:
        raise ContentFormatError(f"{w}.ring", "missing_field" if ring is None else "bad_type")
    return entry


def _cords(data: Any) -> dict[str, Mapping[str, Any]]:
    if not _is_list(data):
        raise ContentFormatError("unthreadings.cords", "bad_type")
    out: dict[str, Mapping[str, Any]] = {}
    for i, given in enumerate(data):
        entry = _fields(given, f"unthreadings.cords[{i}]", CORD)
        if entry["ring"] in out:
            raise ContentFormatError(f"unthreadings.cords[{i}].ring", "duplicate_id")
        out[entry["ring"]] = entry
    return out


def _card(given: Any, w: str) -> LetOut:
    if not _is_map(given):
        raise ContentFormatError(w, "bad_type")
    for name in given:
        if name not in CARD:
            raise ContentFormatError(f"{w}.{name}", "unknown_field")
    for name in CARD:
        if not isinstance(given.get(name), str) or not given[name]:
            raise ContentFormatError(f"{w}.{name}", "bad_type" if name in given else "missing_field")
    return LetOut(given["button"], given["title"], given["promise"])


def _case(given: Any, w: str, cords: Mapping[str, Mapping[str, Any]]) -> Unthreading:
    entry = _fields(given, w, CASE)
    cord = cords.get(entry["ring"])
    if cord is None:
        raise ContentFormatError(f"{w}.ring", "unknown_id")
    whole = {**{k: v for k, v in entry.items() if k not in ("ring", "card")},
             "charms": cord.get("charms"), "subjects": cord.get("subjects"), "hours": 1}
    try:
        case = unthread.case_from_data(whole)
    except unthread.CaseFormatError as e:
        raise ContentFormatError(f"{w}.{e.where}" if e.where else w, e.reason) from None
    return Unthreading(entry["ring"], hanging(case, (), ()),
                       _card(entry["card"], f"{w}.card") if "card" in entry else None)


def unthreadings_from_data(data: Any) -> dict[str, Unthreading]:
    """Each case in `data` by case id, as its ring hangs before any releasing, or `ContentFormatError` (module
    docstring)."""
    if not _is_map(data):
        raise ContentFormatError("unthreadings", "bad_type")
    for name in TOP:
        if name not in data:
            raise ContentFormatError(f"unthreadings.{name}", "missing_field")
    for name in data:
        if name not in TOP:
            raise ContentFormatError(f"unthreadings.{name}", "unknown_field")
    cords = _cords(data["cords"])
    if not _is_list(data["cases"]):
        raise ContentFormatError("unthreadings.cases", "bad_type")
    out: dict[str, Unthreading] = {}
    for i, entry in enumerate(data["cases"]):
        u = _case(entry, f"unthreadings.cases[{i}]", cords)
        if u.case.id in out:
            raise ContentFormatError(f"unthreadings.cases[{i}].id", "duplicate_id")
        out[u.case.id] = u
    return out
