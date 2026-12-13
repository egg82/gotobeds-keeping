"""Every outcome an ask visit records for night work its asker was promised has a reaction (#973): `check_asker_echoes`."""

import json
from collections.abc import Iterator, Mapping
from dataclasses import replace
from functools import cache
from pathlib import Path
from typing import Any

from ...engine import Content, Visit, When, read_when
from ...engine.standing.lapsed import NEVER
from ...minigames import forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading
from ..when_checks import outcomes_of


def _keys(entry: object, visit: str, outcome: str) -> bool:
    when = getattr(entry, "when", None)
    return when is not None and any(c.beat == visit and outcome in c.states for c in when.conditions)


HELD_FILE = Path(__file__).with_name("lapse_held.json")
UNPROMISED = ("left", "declined")


@cache
def shipped_held() -> dict[str, Any]:
    return json.loads(HELD_FILE.read_text(encoding="utf-8"))


def _holds_if(c: When, visit: Visit, ended: str) -> bool | None:
    """Whether condition `c` holds once `visit` ended `ended` (an owing outcome whose promise lapsed, `"left"` or
    `"declined"`), or None when `c` does not read `visit`. A diagnosis let go is never served, so it stands `none` with no
    promise (`standing/lapsed.py`)."""
    if c.lapsed is not None and visit.id in c.lapsed:
        return ended in c.states if ended in visit.on_outcome else NEVER in c.states
    if c.beat == visit.id:
        lapsed = ended in visit.on_outcome or (ended == "left" and visit.kind != "ask")
        return ("none" if lapsed else ended) in c.states
    return None


def _holds(when: When, visit: Visit, ended: str) -> bool:
    found = [h for c in when.conditions if (h := _holds_if(c, visit, ended)) is not None]
    return bool(found) and all(found)


def _reads_lapse(when: When | None, visit: Visit, outcome: str) -> bool:
    return when is not None and not any(c.ending or c.fiction for c in when.conditions) and \
        _holds(when, visit, outcome) and not any(_holds(when, visit, e) for e in UNPROMISED)


def _promises(content: Content) -> Iterator[tuple[int, Visit, str]]:
    pooled = {c.visit for c in content.customers.pool} if content.customers is not None else frozenset[str]()
    for i, v in enumerate(content.visits):
        if v.id not in pooled:
            yield from ((i, v, k) for k, r in v.on_outcome.items() if r.owes_work)


def _is_read(content: Content, visit: Visit, outcome: str) -> bool:
    mine = [s for s in content.scenes if s.echo or visit.villager in s.cast]
    reads = {s.id: read_when(content, s) for s in mine}
    refusals = [set(s.lines) for s in mine if (w := reads[s.id]) is not None and any(_holds(w, visit, e) for e in UNPROMISED)]
    return any(_reads_lapse(reads[s.id], visit, outcome) and not any(set(s.lines) <= r for r in refusals) for s in mine)


def check_lapse_echoes(content: Content, data: Mapping[str, Any] | None = None) -> Iterator[Problem]:
    """`no_lapse_echo` at `visits[i].on_outcome.<pick>` for each reply that owes work (a promise that can lapse) on a visit
    outside the pool, with no scene reading that lapse: one whose `when` holds when that promise lapsed and not when the visit
    was let go or turned down, and that is an `echo` or has the visit's villager in its `cast`, and that plays a line id
    no scene reading the visit let go or turned down also plays (line ids are compared, never text). A diagnosis let go
    is never served and reads as `left` here, so a never-served reader is written as beat `none` plus `lapsed` `never`;
    unless held in `lapse_held.json` (`data` stands in for it), and `held_lapse_echo` at `lapse_held.<visit>.<outcome>` for a held reply that
    is now read. A held line naming a reply this content does not have is not checked. Pool visits are checked by
    `check_echoes`."""
    law = shipped_held() if data is None else data
    held = {(h["visit"], h["outcome"]) for h in law["held"]}
    for i, v, k in _promises(content):
        read = _is_read(content, v, k)
        if not read and (v.id, k) not in held:
            yield Problem(f"visits[{i}].on_outcome.{k}", "no_lapse_echo")
        elif read and (v.id, k) in held:
            yield Problem(f"lapse_held.{v.id}.{k}", "held_lapse_echo")


def check_asker_echoes(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                       callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    """`no_asker_echo` at `visits[i].on_outcome.<pick>` (detail: the outcome) for each outcome an ask visit records when a pick
    meets the request and owes night work (a threading, releasing, calling back or forgetting; a daylight errand is no night's
    work), with no `echo` scene whose `when` has that visit standing in the outcome,
    unless the visit's `reaction` names visits or scenes for that outcome; `unknown_id` at `visits[i].reaction.<outcome>` for a
    name that is neither, and `reaction_not_keyed` there for each one whose `when` does not have the visit in that outcome;
    and `no_lapse_echo` (`check_lapse_echoes`) for a promise that can lapse and has no scene reading its lapse."""
    yield from check_lapse_echoes(content)
    beats = {e.id: e for e in (*content.visits, *content.scenes)}
    echoes = [s for s in content.scenes if s.echo]
    for i, v in enumerate(content.visits):
        if v.kind != "ask":
            continue
        for key, reply in v.on_outcome.items():
            if reply.meets != "request" or not reply.at_night:
                continue
            for outcome in sorted(outcomes_of(content, threadings, unthreadings, replace(v, on_outcome={key: reply}), callings, forgettings)):
                if any(_keys(s, v.id, outcome) for s in echoes):
                    continue
                named = v.reaction.get(outcome, ())
                if not named:
                    yield Problem(f"visits[{i}].on_outcome.{key}", "no_asker_echo", (outcome,))
                for name in named:
                    if name not in beats:
                        yield Problem(f"visits[{i}].reaction.{outcome}", "unknown_id")
                    elif not _keys(beats[name], v.id, outcome):
                        yield Problem(f"visits[{i}].reaction.{outcome}", "reaction_not_keyed")
