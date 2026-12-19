"""Which content ids a checkpoint can hold: every string a `State` stores is either an id of a kind named here, or named
in FREE with why no content change can strand it. KINDS reads each kind's ids from the shipped world, and `ids.json` is
every id of those kinds any release has shipped: it only grows, by `python -m tests.checkpoint_contract.write ids`."""
import json
from collections.abc import Callable
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import Path
from types import NoneType, UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints

from gotobeds_app import engine

MANIFEST = Path(__file__).with_name("ids.json")
Ids = dict[str, set[str]]


def _beats(w: engine.World) -> set[str]:
    return {v.id for v in w.content.visits} | {s.id for s in w.content.scenes}


def _replies(w: engine.World) -> list[engine.Reply]:
    return [r for v in w.content.visits for r in v.on_outcome.values()]


KINDS: dict[str, Callable[[engine.World], set[str]]] = {
    "beat": _beats,
    "outcome": lambda w: {o for v in w.content.visits for o in v.on_outcome},
    "term": lambda w: {t.id for r in _replies(w) for t in r.terms},
    "remedy": lambda w: {r.id for r in w.content.remedies},
    "ingredient": lambda w: {i.id for i in w.content.ingredients},
    "recipe": lambda w: {r.id for r in w.content.recipes},
    "ring": lambda w: {r.id for r in w.content.rings},
    "villager": lambda w: {v.id for v in w.content.villagers},
    "sourcing": lambda w: {s.id for s in w.content.sourcing},
    "entry": lambda w: {e.id for e in w.content.grimoire.entries},
    "shelf": lambda w: {s.id for s in w.content.shelves},
    "introduction": lambda w: {i.id for i in w.content.introductions},
    "ending": lambda w: set() if w.content.endings is None else {e.id for e in w.content.endings.endings},
    "unthreading": lambda w: set(w.releases),
    "calling": lambda w: set(w.callings),
    "forgetting": lambda w: set(w.forgettings),
}

HELD: dict[str, tuple[str, ...]] = {
    "next_up[]": ("beat",), "results[].0": ("beat",), "passed[]": ("beat",), "wants[]": ("beat",),
    "wants_passed[]": ("beat",), "ledger[].visit": ("beat",), "terms[].0": ("beat",), "diagnosed[].0": ("beat",),
    "ledger[].outcome": ("outcome",), "results[].1": ("outcome",), "terms[].1": ("term",),
    "ledger[].owes": ("remedy",), "stock[].0": ("ingredient", "remedy"), "used[].0": ("ingredient",),
    "made[].0": ("recipe",), "last_made[]": ("recipe",), "forgotten[]": ("recipe",), "tried[].0": ("recipe",),
    "ledger[].works": ("ring",), "wall[].ring": ("ring",), "asked[].0": ("ring",), "released[].0": ("ring",),
    "trust[].0": ("villager",), "wall[].holders[]": ("villager",), "met[]": ("villager",), "returned.1": ("villager",),
    "asked[].1": ("villager",), "ending.door": ("villager",), "first_cases[].0": ("villager",),
    "first_cases[].2": ("beat",), "let_go[]": ("beat",),
    "let_down[].0": ("beat",), "stays_away[].0": ("beat",), "let_down[].1": ("outcome",), "pool_echoes[].0": ("beat",),
    "coming[].sourcing": ("sourcing",), "bought[].0": ("sourcing",), "made_for[].0": ("beat",), "made_for[].1": ("recipe",), "learned[].0": ("entry",), "clues[].0": ("shelf",),
    "introduced[].0": ("introduction",), "ending.id": ("ending",),
    "ledger[].releases": ("unthreading",), "ledger[].calls": ("calling",), "wall[].called.0": ("calling",),
    "ledger[].forgets": ("forgetting",), 
}
"""Each stored string that is a content id, by its path in the stored form, and the kinds it may be."""

FREE: dict[str, str] = {
    "draws[].0": "a chance stream's name: a stream no longer drawn is never read",
    "workings[].1": "the engine's working kinds (WORKING_KINDS), not content",
    "released[].1": "how a keeping ended, a code the engine writes",
    "name": "typed by the player",
    "gender": "the engine's GENDERS",
    "kept_label": "a code an ending's scene writes",
    "ending.kind": "the engine's ENDING_KINDS",
    "ending.colouring": "the engine's cost colours",
    "wall[].off[]": "a charm inside an unthreading case: the case's own checks hold its cord, and a removed case is "
                    "`unthreading`",
    "wall[].settled[]": "a subject inside an unthreading case, as `wall[].off[]`",
    "diagnosed[].1": "a condition inside a diagnosis case, read only by the case record as history",
    "said[].0": "what showed a once-limited line (a visit id, or another closer's own key): read only to match, so a removed one is passed over",
    "said[].1": "a once-limited line that was shown: read only to match, so a line no content offers any more is passed over",
    "diagnosed[].2": "a remedy named inside a diagnosis case, read only by the case record as history",
}
"""Each stored string that is not a content id this gate diffs, and why."""


def string_paths(hint: Any, path: str = "") -> list[str]:
    """Every path in a type's stored form whose value is a string, `[]` for a tuple's items and `.n` for a pair's."""
    origin, args = get_origin(hint), get_args(hint)
    if origin in (Union, UnionType):
        return [p for a in args if a is not NoneType for p in string_paths(a, path)]
    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return string_paths(args[0], path + "[]")
        return [p for i, a in enumerate(args) for p in string_paths(a, f"{path}.{i}")]
    if isinstance(hint, type) and is_dataclass(hint):
        hints = get_type_hints(hint)
        return [p for f in fields(hint) for p in string_paths(hints[f.name], f"{path}.{f.name}" if path else f.name)]
    if isinstance(hint, type) and issubclass(hint, Enum):
        return []
    return [path] if hint is str else []


def ids_now(world: engine.World) -> Ids:
    return {kind: read(world) for kind, read in KINDS.items()}


def manifest(path: Path = MANIFEST) -> Ids:
    return {kind: set(ids) for kind, ids in json.loads(path.read_text()).items()}


def grown(old: Ids, now: Ids) -> Ids:
    """The manifest with today's ids added: nothing in it is ever taken out."""
    return {kind: old.get(kind, set()) | now.get(kind, set()) for kind in sorted(set(old) | set(now))}


def stranded(shipped: Ids, now: Ids, retired: Ids) -> Ids:
    """Ids some release shipped that the content no longer has and no upgrade step retires."""
    found = {kind: ids - now.get(kind, set()) - retired.get(kind, set()) for kind, ids in shipped.items()}
    return {kind: ids for kind, ids in found.items() if ids}


def unlisted(shipped: Ids, now: Ids) -> Ids:
    """Ids the content has that the manifest does not: the manifest was not grown."""
    found = {kind: ids - shipped.get(kind, set()) for kind, ids in now.items()}
    return {kind: ids for kind, ids in found.items() if ids}
