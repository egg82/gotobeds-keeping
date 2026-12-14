"""A base and its variants (`Scene.variants`; a line's `variants`, `engine/content/kinds/gated_lines.py`).

- `unknown_id` at `scenes[i].variants[k]` for a variant that is no scene.
- `variant_not_beside_base` there for a variant not placed where its base is: on the same played days and slots, and
  in the same unplaced weeks.
- `variant_twice` there for a variant that is its own base, is a base itself, or is a variant in an earlier group.
- `variant_without_when` there for a variant scene with no `when` (a variant line cannot be written without one).
- `base_steps_aside_by_hand` at `scenes[i].when` (`when[j]` in a list), or `visits[i].<opening|request>[j].when`, for a
  condition of a base's own `when` on a beat its variants key: the order steps it aside, so it lists no states for that.
  A beat the base and every variant key with exactly the same states is shared, and not refused.
- `base_never_comes` at `scenes[i].variants` for a base whose variants name every state it could read of a beat they
  key (`reads.py`): it is never played.
- `variant_points_elsewhere` at `visits[i].request[j].variants[k]` for a request line variant whose spans' `points_at` differ from
  its base's: every path through a request keeps the same clues."""

from collections.abc import Iterator

from ...engine import Content, Line, Scene, Visit, When
from ..problem import Problem
from ..when_checks import conditions
from .paths import line_at
from .reads import beats_of, keyed, shared


def check_variants(content: Content) -> Iterator[Problem]:
    seen: set[str] = set()
    bases = {s.id for s in content.scenes if s.variants}
    for i, base in enumerate(content.scenes):
        for k, v in enumerate(base.variants):
            yield from _variant(content, base, v, f"scenes[{i}].variants[{k}]", v in seen or v == base.id or v in bases)
            seen.add(v)
        yield from _by_hand(base.when, f"scenes[{i}].when", set(keyed(content, base)) if base.variants else set())
        if base.variants and _never(content, base):
            yield Problem(f"scenes[{i}].variants", "base_never_comes")
    for i, visit in enumerate(content.visits):
        yield from _lines(content, visit, f"visits[{i}]")


def _placed(content: Content, beat: str) -> frozenset[tuple[str, int, str]]:
    played = {("day", d.day, str(slot)) for d in content.days.played for slot, beats in d.beats.items() if beat in beats}
    return frozenset(played | {("week", u.week, "") for u in content.days.unplaced if u.beat == beat})


def _variant(content: Content, base: Scene, v: str, where: str, twice: bool) -> Iterator[Problem]:
    scene = content.scene_by_id.get(v)
    if scene is None:
        yield Problem(where, "unknown_id")
        return
    if twice:
        yield Problem(where, "variant_twice")
    if _placed(content, v) != _placed(content, base.id):
        yield Problem(where, "variant_not_beside_base")
    if scene.when is None:
        yield Problem(where, "variant_without_when")


def _never(content: Content, base: Scene) -> bool:
    read = content.reads.get(base.id)
    return read is not None and any(not c.states for c in read.conditions if c.beat in keyed(content, base))


def _by_hand(when: When | None, where: str, key: set[str]) -> Iterator[Problem]:
    yield from (Problem(at, "base_steps_aside_by_hand") for at, c in conditions(when, where) if c.beat in key)


def _points(line: Line | None) -> frozenset[tuple[str, str]]:
    return frozenset((p.kind, p.id) for s in (line.spans if line else ()) for p in s.points_at)


def _lines(content: Content, visit: Visit, where: str) -> Iterator[Problem]:
    for field, ids, whens, before in (("opening", visit.opening, visit.opening_when, visit.opening_before),
                                      ("request", visit.request, visit.request_when, visit.request_before)):
        for j, members in enumerate(before):
            if not members or (j + 1 < len(before) and j in before[j + 1]):
                continue
            named = [whens[k] for k in members]
            key = {b for w in named for b in beats_of(w)} - shared(whens[j], named)
            yield from _by_hand(whens[j], f"{where}.{line_at(field, before, j)}.when", key)
            if field == "request":
                base = _points(content.line_by_id.get(ids[j]))
                yield from (Problem(f"{where}.{line_at('request', before, k)}", "variant_points_elsewhere") for k in members
                            if _points(content.line_by_id.get(ids[k])) != base)
