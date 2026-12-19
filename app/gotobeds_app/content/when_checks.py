"""The checks on a beat's `when`, on a beat's state, a patron's trust, last terms or way, a ring, the marsh's hold or a villager's asking, each
condition of a `when` checked alone, on the `when` each Saltcote child stands by, and on every offer having its echo
(docs/decisions/counter.md, "Declining is a verb on every offer": a beat whose `when` is the offer standing `"declined"`
and nothing else, placed after the last day it can still be turned down, so it always comes once it has been; an offer
with no played day after that day leaves its decline to the endings) (the reasons and their `where` paths:
`content/__init__.py`)."""

from collections.abc import Iterator, Mapping

from ..engine import ASKED_STATES, BANDS, CERTAIN_DAYS, DECLINED, HOLD_BANDS, TERM_KINDS, RING_STATES, WAY_STATES, Content, Visit, When, read_when, worth
from ..engine.counter.lapsing.pool_echo import POOL_STATES
from ..minigames import forget, ring
from .problem import Problem
from .returns.state_when import state_when
from .endings.checks import ending_when
from .news.checks import news_candidates, said_when
from .dressing.checks import dressing_whens
from .openings.checks import opening_whens, request_whens
from .callings import BottleCalling
from .unthreadings import Unthreading
from .lapsed.checks import lapsed_when
from .offers.rival_trade import rival_trade_when

NO_FORGETTINGS: Mapping[str, forget.Case] = {}

UNSETTLED = frozenset({"unmet", "open", "owed"})
"""States a beat leaves again: a visit's `when` may not name them, or the calendar could show it coming and be wrong."""


def outcomes_of(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
             visit: Visit, callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> set[str]:
    """The outcomes `visit` can record: a reply's own outcome; for a reply owing a keeping, each outcome its ring's
    threading case holds with (`engine/back_room/night.py` records that); for one owing a releasing, its case's
    outcome (`engine/back_room/release.py`); for one owing a calling back, its case's outcome (`engine/back_room/call.py`);
    for one owing a forgetting, each of its case's outcomes (`engine/back_room/forgetting.py`)."""
    rings = {r.id: r.threading or "" for r in content.rings}
    out: set[str] = set()
    for key, reply in visit.on_outcome.items():
        if reply.forgets is not None:
            out |= set(c.outcomes.values()) if (c := forgettings.get(reply.forgets)) is not None else set()
        elif reply.releases is not None:
            out |= {u.case.outcome for u in (unthreadings.get(reply.releases),) if u is not None}
        elif reply.calls is not None:
            out |= {c.case.outcome for c in (callings.get(reply.calls),) if c is not None}
        elif reply.works is None:
            out.add(key)
        elif (case := threadings.get(rings.get(reply.works, ""))) is not None:
            out |= set(case.outcomes)
    return out


def beat_states(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                beat: str, callings: Mapping[str, BottleCalling] | None = None,
                forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS) -> set[str]:
    """Every state `beat` can stand in (`engine/passing/beat_state.py`). `let_go` is recorded for a pooled visit's
    promise let go by `engine/counter/lapsing/let_it_go.py`."""
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        return {"unmet", "seen", "handed"} if any(s.id == beat and s.collects is not None for s in content.scenes) else {"unmet", "seen"}
    if visit.kind == "trade":
        return {"unmet", "traded", "left"}
    results = outcomes_of(content, threadings, unthreadings, visit, callings or {}, forgettings)
    again = {s for v in content.visits if v.second_chance_of == beat
             for s in beat_states(content, threadings, unthreadings, v.id, callings, forgettings)}
    if visit.kind == "ask":
        return {"unmet", "left", "none", "owed", DECLINED, *results, *again}
    owes = any(r.owes_work for r in visit.on_outcome.values())
    pooled = owes and content.customers is not None and visit.id in content.customers.visits
    return {"unmet", "open", "none", *results, *(["owed"] if owes else []), *(["let_go"] if pooled else []),
            *(["left"] if visit.due_in_days is None else [DECLINED]), *again}


def placed_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}


def last_open(content: Content, beat: str, day: int) -> int:
    """The last day `beat`, placed on `day`, can still stand unsettled: its due day, or the day itself; a lapsed calling
    that stays (`Reply.stays_until`) can still be called until that day."""
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        return day
    stays = (r.stays_until or 0 for r in visit.on_outcome.values())
    return max((day + (visit.due_in_days or 0), *stays))


def _visit_when(content: Content, where: str, beat: str, anchor: str, states: tuple[str, ...],
                can: set[str]) -> Iterator[Problem]:
    """A visit's `when` on the beat `anchor`."""
    yield from (Problem(f"{where}.is[{j}]", "unsettled_state") for j, x in enumerate(states) if x in UNSETTLED & can)
    days = placed_days(content)
    if beat in days and anchor in days and days[beat] <= last_open(content, anchor, days[anchor]) + CERTAIN_DAYS:
        yield Problem(where, "when_too_soon")


def check_whens(content: Content, threadings: Mapping[str, ring.Case],
                unthreadings: Mapping[str, Unthreading] | None = None,
                callings: Mapping[str, BottleCalling] | None = None,
                forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS) -> tuple[Problem, ...]:
    """Every problem with a visit's or scene's `when`, visits first, each in data order. An `unannounced` visit's is
    checked as a scene's: the calendar never lists it, so it cannot make the calendar wrong."""
    return tuple(_whens(content, threadings, unthreadings or {}, callings or {}, forgettings))


def last_trust_move(content: Content, patron: str, day: int, beat: str | None = None) -> int | None:
    """The last day anything can move `patron`'s trust, from the visits placed on or before day `day` other than `beat`;
    None when nothing can. Each source counts up to its due day: a visit concluding with a reply that moves the patron's
    trust (its `credits`, else the visit's villager, by a `meets` worth trust), and the patron's own promise left owed,
    lapsing (`standing/patrons.py`). Terms move no trust (design ruling on #96)."""
    days, last = placed_days(content), None
    for v in content.visits:
        if v.id == beat or days.get(v.id, day + 1) > day:
            continue
        replies = v.on_outcome.values()
        concludes = any((r.credits or v.villager) == patron and worth(r) for r in replies)
        lapses = v.villager == patron and any(r.owes_work for r in replies)
        if concludes or lapses:
            due = last_open(content, v.id, days[v.id])
            last = due if last is None else max(last, due)
    return last


def trust_settled(content: Content, patron: str, beat: str) -> bool:
    """Nothing can move `patron`'s trust once the calendar could first show `beat`: the last day anything can
    (`last_trust_move`) is more than `engine.CERTAIN_DAYS` before its day."""
    day = placed_days(content).get(beat)
    if day is None:
        return False
    last = last_trust_move(content, patron, day, beat)
    return last is None or day > last + CERTAIN_DAYS


def trust_when(content: Content, where: str, when: When, beat: str | None) -> Iterator[Problem]:
    """A `when` on a patron's trust; `beat` is the visit that waits on it, or None for anything else. A band is not
    settled while trust can still move into or out of it, so a visit may wait on one only once `trust_settled`: else the
    calendar would show it coming, or not, and be wrong."""
    role = next((v.role for v in content.villagers if v.id == when.trust), None)
    if role is None:
        yield Problem(f"{where}.trust", "unknown_id")
    elif role != "patron":
        yield Problem(f"{where}.trust", "not_patron")
    for j, x in enumerate(when.states):
        if x not in BANDS:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif beat is not None and not trust_settled(content, when.trust or "", beat):
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def conditions(when: When | None, where: str) -> Iterator[tuple[str, When]]:
    """Each condition of `when` with its `where` path: `where` itself for a single condition, `where[j]` in a list."""
    if when is None:
        return
    found = when.conditions
    yield from ((where if len(found) == 1 else f"{where}[{j}]", c) for j, c in enumerate(found))


def asked_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on a villager's asking. Asking can still happen, so a visit may not wait on it (as on trust)."""
    if all(v.id != when.asked for v in content.villagers):
        yield Problem(f"{where}.asked", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in ASKED_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def way_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on how far a patron's way has come. A piece can still be written, so a visit may not wait on it."""
    if all(e.about != ("way", when.way) for e in content.grimoire.entries):
        yield Problem(f"{where}.way", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in WAY_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def ring_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on where a ring stands. A ring can still be hung, renewed or let go, so a visit may not wait on it."""
    if all(r.id != when.ring for r in content.rings):
        yield Problem(f"{where}.ring", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in RING_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def hold_when(where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on the marsh's hold. Its bands move with the night's work, so a visit may not wait on one, as on trust."""
    bands = HOLD_BANDS.get(when.hold or "")
    if bands is None:
        yield Problem(f"{where}.hold", "unknown_id")
    for j, x in enumerate(when.states):
        if bands is not None and x not in bands:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def terms_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on a patron's last terms, or one job's. Terms are still to be taken, so a visit may not wait on them (as
    on trust)."""
    if all(v.id != when.terms or v.role != "patron" for v in content.villagers):
        yield Problem(f"{where}.terms", "unknown_id")
    if when.job is not None and all(v.id != when.job or v.villager != when.terms
                                    or not any(r.terms for r in v.on_outcome.values()) for v in content.visits):
        yield Problem(f"{where}.job", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in TERM_KINDS:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def pool_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on a villager's ordinary visit let down: the villager has a pool visit, and each state is one of
    `POOL_STATES`. What it reads moves with play, so a visit may not wait on it (as on trust)."""
    pool = content.customers
    if pool is None or all(content.visit_by_id[v].villager != when.pool for v in pool.visits):
        yield Problem(f"{where}.pool", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in POOL_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def gated(content: Content) -> list[tuple[str, str, When | None, bool]]:
    """Every `when` content carries: its `where` path, the beat it gates (a dressing option's place), the `when` and
    whether the calendar shows the beat coming by it (a visit's own or a `stops_by` scene's; an `unannounced` visit's, any other scene's, a news candidate's
    and a dressing option's are not)."""
    out = [(f"visits[{i}]", v.id, v.when, not v.unannounced) for i, v in enumerate(content.visits)]
    out += [(f"scenes[{i}]", s.id, s.when, s.stops_by) for i, s in enumerate(content.scenes)]
    out += [(where, place, when, False) for where, place, when in (*dressing_whens(content), *opening_whens(content), *request_whens(content))]
    return out + [(where, beat, n.when, False) for where, beat, n in news_candidates(content)]


def _whens(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
           callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    yield from (Problem(f"visits[{i}].unannounced", "unannounced_without_when")
                for i, v in enumerate(content.visits) if v.unannounced and v.when is None)
    beats, days = {v.id for v in content.visits} | {s.id for s in content.scenes}, placed_days(content)
    for w, beat, when, is_visit in gated(content):
        for at, c in conditions(when, f"{w}.when"):
            if c.trust is not None:
                yield from trust_when(content, at, c, beat if is_visit else None)
            if c.hold is not None:
                yield from hold_when(at, c, is_visit)
            if c.said is not None:
                yield from said_when(content, at, c, is_visit)
            if c.asked is not None:
                yield from asked_when(content, at, c, is_visit)
            if c.terms is not None:
                yield from terms_when(content, at, c, is_visit)
            if c.on_ending:
                yield from ending_when(content, at, c, beat, is_visit)
            if c.way is not None:
                yield from way_when(content, at, c, is_visit)
            if c.ring is not None:
                yield from ring_when(content, at, c, is_visit)
            if c.pool is not None:
                yield from pool_when(content, at, c, is_visit)
            if c.lapsed is not None:
                yield from lapsed_when(content, at, c, is_visit)
            yield from rival_trade_when(content, at, c, beat, is_visit, days)
            yield from state_when(at, c, is_visit, {s.id for s in content.shelves}, {r.id for r in content.recipes})
            if c.beat is None or c.beat not in beats:
                continue
            can = beat_states(content, threadings, unthreadings, c.beat, callings, forgettings)
            yield from (Problem(f"{at}.is[{j}]", "unknown_state") for j, x in enumerate(c.states) if x not in can)
            if is_visit:
                yield from _visit_when(content, at, beat, c.beat, c.states, can)

def check_echoes(content: Content) -> tuple[Problem, ...]:
    """`decline_without_echo` at `visits[i]` for a placed offer with a played day after its last open day and no echo
    placed after it; a guided First's visit is never declined, so it needs none."""
    return tuple(_echoes(content))


def _echo_days(content: Content, days: dict[str, int]) -> dict[str, list[int]]:
    """Each offer an echo answers, with the days its echoes are placed on."""
    out: dict[str, list[int]] = {}
    for entry in (*content.visits, *content.scenes):
        when = read_when(content, entry)
        if when is not None and not when.also and when.beat is not None and when.states == (DECLINED,) and entry.id in days:
            out.setdefault(when.beat, []).append(days[entry.id])
    return out


def _echoes(content: Content) -> Iterator[Problem]:
    days = placed_days(content)
    echoes = _echo_days(content, days)
    for i, v in enumerate(content.visits):
        if not v.is_offer or v.guided or v.id not in days:
            continue
        settled = last_open(content, v.id, days[v.id])
        if any(d.day > settled for d in content.days.played) and not any(d > settled for d in echoes.get(v.id, ())):
            yield Problem(f"visits[{i}]", "decline_without_echo")
