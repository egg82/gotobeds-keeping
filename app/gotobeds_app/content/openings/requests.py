"""Every path through a visit's request keeps the same clue spans: a request line with a `when` is said on some paths
only, so it needs a sibling in the same request, said on every other path, carrying the same `points_at`.

`unpaired_request_when` at `visits[i].request[j].when` for a request line outside a variant group (those keep their
base's clues: `variants/checks.py`) whose `when` is not one condition on a beat's state or a ring's state (no `also`), or
which has no other request line in the visit whose `when` is one condition on the same beat or ring naming exactly the
states it can stand in (`when_checks.beat_states`, `engine.RING_STATES`) that this one does not, with the same set of
`points_at` over its spans."""

from collections.abc import Iterator, Mapping

from ...engine import RING_STATES, Content, Line, Visit, When
from ...minigames import forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading
from ..variants.paths import line_at
from ..when_checks import NO_FORGETTINGS, beat_states


def check_requests(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                   callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS) -> Iterator[Problem]:
    by_id = {x.id: x for x in content.lines}
    for i, v in enumerate(content.visits):
        grouped = {k for j, members in enumerate(v.request_before) for k in (*members, j) if members}
        for j, when in enumerate(v.request_when):
            if when is None or j in grouped:
                continue
            can = _states(content, threadings, unthreadings, callings, forgettings, when)
            if not _paired(v, j, when, can, by_id):
                yield Problem(f"visits[{i}].{line_at('request', v.request_before, j)}.when", "unpaired_request_when")


def _states(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
            callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case], when: When) -> set[str]:
    if when.beat is not None:
        return beat_states(content, threadings, unthreadings, when.beat, callings, forgettings)
    return set(RING_STATES) if when.ring is not None else set()


def _subject(when: When | None) -> tuple[str, str] | None:
    """The one beat or ring a `when` reads, or None for any other condition or one with an `also`."""
    if when is None or when.also:
        return None
    return ("beat", when.beat) if when.beat is not None else ("ring", when.ring) if when.ring is not None else None


def _points(line: Line | None) -> frozenset[tuple[str, str]]:
    return frozenset((p.kind, p.id) for s in (line.spans if line else ()) for p in s.points_at)


def _paired(v: Visit, j: int, when: When, can: set[str], by_id: Mapping[str, Line]) -> bool:
    rest = can - set(when.states)
    clues = _points(by_id.get(v.request[j]))
    return _subject(when) is not None and any(
        k != j and _subject(other) == _subject(when) and other is not None and set(other.states) == rest
        and _points(by_id.get(x)) == clues for k, (x, other) in enumerate(zip(v.request, v.request_when, strict=True)))
