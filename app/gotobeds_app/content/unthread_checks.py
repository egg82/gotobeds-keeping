"""The checks that tie the releasing cases (`unthreadings.py`) to the rings and the visits that owe them, and play each
case from every way its ring can hang when it comes.

A ring's cases come in the order of the played days whose visits owe them. Before each, every earlier case on the ring
was either missed (the ring hangs as it was) or released by one of its winning plans (those charms off, its subjects
settled); every one of those start states is checked, so a case still solves when an earlier visit went unserved. Cases
one visit owes through different replies are alternatives (`alternatives`): the visit ends one way, so each is checked
from the starts before any of them, never from another's.
Of the `when`s on the visits that owe a case, only those waiting on an earlier releasing on the same ring having been
done are followed (`needs`): that case is checked only from starts with that releasing's subjects settled. Every other
`when` is not followed, so a gated case is checked from more starts than it can meet, never fewer.

Problems, in order: `unknown_id` at `unthreadings.cases[i].ring` for a ring content does not have; `case_fails` at
`unthreadings.<case id>`, detail the solver's failure codes (plus `not_cumulative` when an earlier case on the ring
freed a subject this one does not list in `frees`, `nothing_to_free` when they freed every one), followed for a start other than the ring as first hung by
`off=<charm ids>` and `settled=<subject ids>`; `partial_without_card` at `unthreadings.<case id>.card` for a case that
frees only part of its ring and names no part, and `card_on_whole` there for one that frees the whole ring and does; then per visit reply naming `releases`, `unknown_id` at
`visits[i].on_outcome.<k>.releases` for a case not here and `owes_without_due` there when the visit has no
`due_in_days`."""

from collections.abc import Iterator, Mapping
from functools import cache

from ..engine import Content
from ..minigames.ring import unthread
from .problem import Problem
from .unthreadings import Unthreading, hanging

NOT_CUMULATIVE = "not_cumulative"
NOTHING_TO_FREE = "nothing_to_free"

type Start = tuple[tuple[str, ...], tuple[str, ...]]
"""(charm ids off the cord, subject ids settled), each in cord or subject order."""


def owing_order(content: Content, unthreadings: Mapping[str, Unthreading]) -> list[str]:
    """Every case id, in the order of the played days whose visits owe them; cases no visit owes go last."""
    visits = {v.id: v for v in content.visits}
    out: list[str] = []
    for day in sorted(content.days.played, key=lambda d: d.day):
        for beats in day.beats.values():
            for beat in beats:
                visit = visits.get(beat)
                for reply in visit.on_outcome.values() if visit else ():
                    if reply.releases is not None and reply.releases in unthreadings and reply.releases not in out:
                        out.append(reply.releases)
    return out + [c for c in unthreadings if c not in out]


def alternatives(content: Content, unthreadings: Mapping[str, Unthreading]) -> dict[str, frozenset[str]]:
    """Each case one visit owes beside another, with every case it is owed beside (itself included)."""
    out: dict[str, frozenset[str]] = {}
    for v in content.visits:
        owed = frozenset(r.releases for r in v.on_outcome.values() if r.releases is not None and r.releases in unthreadings)
        for c in owed if len(owed) > 1 else ():
            out[c] = out.get(c, frozenset()) | owed
    return out


def _canonical(case: unthread.Case, off: set[str], settled: set[str]) -> Start:
    return (tuple(c.id for c in case.charms if c.id in off), tuple(s.id for s in case.subjects if s.id in settled))


@cache  # the content check and the size plan both walk every start, and tests re-check the shipped rings
def _checked(case: unthread.Case, start: Start) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...]]:
    """The case's failures from `start`, and its winning plans from there."""
    off, settled = start
    if not set(settled) <= set(case.frees):
        return (NOT_CUMULATIVE,), ()
    if set(case.frees) <= set(settled):
        return (NOTHING_TO_FREE,), ()
    check = unthread.check_case(hanging(case, off, settled))
    return check.failures, check.winners


def needs(content: Content, ring_cases: Mapping[str, Unthreading]) -> dict[str, list[frozenset[str]]]:
    """For each case on one ring, each visit owing it with the subjects its `when` needs settled: those of an earlier
    releasing on the ring whose outcome the `when` waits on (empty for a visit that waits on none)."""
    by_outcome = {u.case.outcome: frozenset(u.case.frees) for u in ring_cases.values()}
    out: dict[str, list[frozenset[str]]] = {c: [] for c in ring_cases}
    for v in content.visits:
        need: frozenset[str] = frozenset()
        for c in v.when.conditions if v.when is not None else ():
            if c.beat is not None and c.states and all(s in by_outcome for s in c.states):
                need |= frozenset[str].intersection(*(by_outcome[s] for s in c.states))
        for r in v.on_outcome.values():
            if r.releases in out:
                out[r.releases].append(need)
    return out


def meets(owed: list[frozenset[str]], start: Start) -> bool:
    """Some visit owing the case can come at `start` (`needs`); a case no visit owes meets every start."""
    return not owed or any(n <= set(start[1]) for n in owed)


def walk_starts(order: list[str], unthreadings: Mapping[str, Unthreading], owed: Mapping[str, list[frozenset[str]]],
                together: Mapping[str, frozenset[str]]) -> Iterator[tuple[str, Start, tuple[str, ...]]]:
    """Each case in `order` (one ring's) from each start the ring's earlier cases can leave and some visit owing it can
    come at (`owed`, from `needs`), with the solver's failures from there. Alternatives (`together`, from `alternatives`)
    each start from the starts before the first of them."""
    starts: set[Start] = {((), ())}
    base, group = set(starts), frozenset[str]()
    for case_id in order:
        if case_id not in group:
            base, group = set(starts), together.get(case_id, frozenset({case_id}))
        case = unthreadings[case_id].case
        for start in sorted(s for s in base if meets(owed[case_id], s)):
            failures, winners = _checked(case, start)
            yield case_id, start, failures
            for plan in () if failures else winners:
                starts.add(_canonical(case, {*start[0], *plan}, {*start[1], *case.frees}))


def _ring_cases(content: Content, order: list[str], unthreadings: Mapping[str, Unthreading]) -> Iterator[Problem]:
    owed = needs(content, {c: unthreadings[c] for c in order})
    for case_id, start, failures in walk_starts(order, unthreadings, owed, alternatives(content, unthreadings)):
        if failures:
            where = () if start == ((), ()) else (f"off={','.join(start[0])}", f"settled={','.join(start[1])}")
            yield Problem(f"unthreadings.{case_id}", "case_fails", (*failures, *where))


def live_charms(case: unthread.Case, start: Start) -> int:
    """The charms of `case` in play from `start` (`Case.standing`): neither gone nor another visit's."""
    return len(hanging(case, *start).live)


def _cards(unthreadings: Mapping[str, Unthreading]) -> Iterator[Problem]:
    for case_id, u in unthreadings.items():
        if u.case.partial != (u.card is not None):
            yield Problem(f"unthreadings.{case_id}.card", "partial_without_card" if u.case.partial else "card_on_whole")


def _replies(content: Content, unthreadings: Mapping[str, Unthreading]) -> Iterator[Problem]:
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            if r.releases is None:
                continue
            w = f"visits[{i}].on_outcome.{k}.releases"
            if r.releases not in unthreadings:
                yield Problem(w, "unknown_id")
            if v.due_in_days is None:
                yield Problem(w, "owes_without_due")


def check_unthreadings(content: Content, unthreadings: Mapping[str, Unthreading]) -> tuple[Problem, ...]:
    """Every problem (module docstring), in order."""
    rings = {r.id for r in content.rings}
    found = [Problem(f"unthreadings.cases[{i}].ring", "unknown_id") for i, u in enumerate(unthreadings.values())
             if u.ring not in rings]
    order = owing_order(content, unthreadings)
    for ring in dict.fromkeys(unthreadings[c].ring for c in order):
        found += _ring_cases(content, [c for c in order if unthreadings[c].ring == ring], unthreadings)
    return (*found, *_cards(unthreadings), *_replies(content, unthreadings))
