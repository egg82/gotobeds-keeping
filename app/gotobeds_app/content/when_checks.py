"""The checks on a beat's `when` and a scene's `trust` (the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator, Mapping

from ..engine import BANDS, CERTAIN_DAYS, Content, Visit, When
from ..minigames import ring
from .problem import Problem

UNSETTLED = frozenset({"unmet", "open", "owed"})
"""States a beat leaves again: a visit's `when` may not name them, or the calendar could show it coming and be wrong."""


def _results(content: Content, threadings: Mapping[str, ring.Case], visit: Visit) -> set[str]:
    """The outcomes `visit` can record: a reply's own outcome, or, for a reply owing a keeping, each outcome its ring's
    threading case holds with (`engine/back_room/night.py` records that)."""
    rings = {r.id: r.threading for r in content.rings}
    out: set[str] = set()
    for key, reply in visit.on_outcome.items():
        if reply.works is None:
            out.add(key)
        elif (case := threadings.get(rings.get(reply.works, ""))) is not None:
            out |= set(case.holds.values())
    return out


def _states(content: Content, threadings: Mapping[str, ring.Case], beat: str) -> set[str]:
    """Every state `beat` can stand in (`engine/passing/beat_state.py`)."""
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        return {"unmet", "seen"}
    if visit.kind == "trade":
        return {"unmet", "traded", "left"}
    results = _results(content, threadings, visit)
    if visit.kind == "ask":
        return {"unmet", "left", "none", "owed", *results}
    owes = any(r.hands_over is not None or r.works is not None for r in visit.on_outcome.values())
    return {"unmet", "open", "none", *results, *(["owed"] if owes else []),
            *(["left"] if visit.due_in_days is None else [])}


def _days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def _last_open(content: Content, beat: str, day: int) -> int:
    """The last day `beat`, placed on `day`, can still stand unsettled: its due day, or the day itself."""
    visit = next((v for v in content.visits if v.id == beat), None)
    return day + (visit.due_in_days or 0) if visit is not None else day


def _visit_when(content: Content, where: str, beat: str, when: When, can: set[str]) -> Iterator[Problem]:
    yield from (Problem(f"{where}.is[{j}]", "unsettled_state") for j, x in enumerate(when.states) if x in UNSETTLED & can)
    days = _days(content)
    if beat in days and when.beat in days and days[beat] <= _last_open(content, when.beat, days[when.beat]) + CERTAIN_DAYS:
        yield Problem(where, "when_too_soon")


def check_whens(content: Content, threadings: Mapping[str, ring.Case]) -> tuple[Problem, ...]:
    """Every problem with a visit's or scene's `when` states, visits first, each in data order; then with each scene's
    `trust`."""
    return (*_whens(content, threadings), *_trusts(content))


def _trusts(content: Content) -> Iterator[Problem]:
    roles = {v.id: v.role for v in content.villagers}
    for i, s in enumerate(content.scenes):
        if s.trust is None:
            continue
        where = f"scenes[{i}].trust"
        if roles.get(s.trust.patron, "patron") != "patron":
            yield Problem(f"{where}.patron", "not_patron")
        elif s.trust.patron not in roles:
            yield Problem(f"{where}.patron", "unknown_id")
        yield from (Problem(f"{where}.is[{j}]", "unknown_state") for j, x in enumerate(s.trust.bands) if x not in BANDS)


def _whens(content: Content, threadings: Mapping[str, ring.Case]) -> Iterator[Problem]:
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    gated = [(f"visits[{i}]", v.id, v.when, True) for i, v in enumerate(content.visits)]
    gated += [(f"scenes[{i}]", s.id, s.when, False) for i, s in enumerate(content.scenes)]
    for w, beat, when, is_visit in gated:
        if when is None or when.beat not in beats:
            continue
        can = _states(content, threadings, when.beat)
        yield from (Problem(f"{w}.when.is[{j}]", "unknown_state") for j, x in enumerate(when.states) if x not in can)
        if is_visit:
            yield from _visit_when(content, f"{w}.when", beat, when, can)
