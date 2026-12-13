"""The check that a close scene keyed on what a keeping did also keys on a later beat that lets that keeping go
(issue #992): `let_go_unkeyed` at `scenes[k].when[j]`, detail the later beat's id, for a close scene (`close_scenes`)
whose condition `j` names an outcome a visit records by tying, releasing or calling back a ring, when a visit's reply or
a scene `lets_go` of that ring (a forgetting's reply too: it lets go once burnt) and the scene's `when` has no condition
on that beat. A later beat is passed over when its `when` cannot hold beside the outcome: it keys on a beat the scene, the outcome's visit or the
outcome itself already pins to states it does not share."""

from collections.abc import Iterator, Mapping

from ...engine import Content, Visit, When, close_scenes
from ...minigames import ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading


def check_let_go(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                 callings: Mapping[str, BottleCalling]) -> Iterator[Problem]:
    letters = _letters(content)
    named = close_scenes(content)
    for k, scene in enumerate(content.scenes):
        if scene.id not in named or scene.when is None:
            continue
        conditions = scene.when.conditions
        for j, c in enumerate(conditions):
            where = f"scenes[{k}].when" if len(conditions) == 1 else f"scenes[{k}].when[{j}]"
            for later in sorted(_unkeyed(content, threadings, unthreadings, callings, letters, conditions, c)):
                yield Problem(where, "let_go_unkeyed", (later,))


def _unkeyed(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
             callings: Mapping[str, BottleCalling], letters: Mapping[str, set[str]],
             conditions: tuple[When, ...], c: When) -> set[str]:
    """The beats that let go the ring an outcome `c` names keeps, which can follow it and `conditions` do not key on."""
    visit = content.visit_by_id.get(c.beat or "")
    if visit is None:
        return set()
    subjects = _subjects(content, threadings, unthreadings, callings, visit)
    keyed = {x.beat for x in conditions}
    pinned = _pins((*conditions, *(visit.when.conditions if visit.when is not None else ())))
    out: set[str] = set()
    for outcome in c.states:
        known = {**pinned, visit.id: pinned.get(visit.id, frozenset({outcome})) & {outcome}}
        out |= {b for r in subjects.get(outcome, ()) for b in letters.get(r, ()) if b not in keyed and _can_follow(content, b, known)}
    return out


def _subjects(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
              callings: Mapping[str, BottleCalling], visit: Visit) -> dict[str, set[str]]:
    """Each outcome `visit` (or a second chance of it) records by tying, releasing or calling back a ring: that ring."""
    threading_of = {r.id: r.threading or "" for r in content.rings}
    out: dict[str, set[str]] = {}
    for v in (visit, *(x for x in content.visits if x.second_chance_of == visit.id)):
        for reply in v.on_outcome.values():
            if reply.calls is not None and (b := callings.get(reply.calls)) is not None and b.ring is not None:
                out.setdefault(b.case.outcome, set()).add(b.ring)
            elif reply.releases is not None and (u := unthreadings.get(reply.releases)) is not None:
                out.setdefault(u.case.outcome, set()).add(u.ring)
            elif reply.works is not None and (case := threadings.get(threading_of.get(reply.works, ""))) is not None:
                for o in case.outcomes:
                    out.setdefault(o, set()).add(reply.works)
    return out


def _letters(content: Content) -> dict[str, set[str]]:
    """Each ring, with the visits whose reply lets it go and the scenes that do."""
    out: dict[str, set[str]] = {}
    for v in content.visits:
        for reply in v.on_outcome.values():
            if reply.lets_go is not None:
                out.setdefault(reply.lets_go, set()).add(v.id)
    for s in content.scenes:
        if s.lets_go is not None:
            out.setdefault(s.lets_go, set()).add(s.id)
    return out


def _pins(conditions: tuple[When, ...]) -> dict[str, frozenset[str]]:
    out: dict[str, frozenset[str]] = {}
    for x in conditions:
        if x.beat is not None:
            out[x.beat] = out.get(x.beat, frozenset(x.states)) & frozenset(x.states)
    return out


def _can_follow(content: Content, beat: str, known: Mapping[str, frozenset[str]]) -> bool:
    visit = content.visit_by_id.get(beat)
    when = visit.when if visit is not None else content.scene_by_id[beat].when
    return when is None or all(x.beat is None or x.beat not in known or known[x.beat] & set(x.states) for x in when.conditions)
