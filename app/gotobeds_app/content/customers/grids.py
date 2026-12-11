"""Every diagnosis visit's grid can be read from what it says (docs/decisions/teaching.md, "Minigames teach by trying, not
by text"): the features its said lines point at, marked as the case's truth, with the ringed features (an
evidence-only row has no truth, so it never counts), leave exactly one
condition standing, or two for a case marked `dilemma`, on a first visit and on a return.

- `grid_open` at `visits[i].request` for a first visit (the request lines) and at `visits[i].again` for a return (`again`,
  `again_signs`, then the request lines after the first two, as `engine/counter/news.py`'s `request_lines` says them),
  detail the conditions left standing, when that is not the case's `standing_wanted`. News is left out: which candidate is said depends
  on the save.
- `again_signs_missing` at `visits[i].again` for a visit with an `again` line and two or more request lines but no
  `again_signs`, and `again_signs_span` at `visits[i].again_signs[j]` for one whose pieces are not its second request
  line's: a return says the signs in new words, never fewer clues. Each `again` candidate is read as a return at
  `visits[i].again` (the first) or `visits[i].again[j]`."""

from collections.abc import Iterator, Mapping

from ...engine import Content, Line, Visit
from ...minigames.diagnosis import Case, survivors
from ..problem import Problem


Lines = Mapping[str, Line]


def _points(lines: Lines, line: str | None) -> set[tuple[str, str]]:
    found = None if line is None else lines.get(line)
    return {(p.kind, p.id) for s in (found.spans if found else ()) for p in s.points_at}


def paths(visit: Visit) -> dict[str, tuple[str, ...]]:
    """The lines each way a visit can be said, keyed by the field a failure is reported at."""
    out = {"request": visit.request}
    for i, again in enumerate(visit.again):
        signs = (visit.again_signs[min(i, len(visit.again_signs) - 1)],) if visit.again_signs else ()
        out["again" if i == 0 else f"again[{i}]"] = (again, *signs, *visit.request[2:])
    return out


def standing(lines: Lines, case: Case, said: tuple[str, ...]) -> tuple[str, ...]:
    """The conditions left standing once the features `said` points at, and the ringed ones, are marked as the truth. An
    evidence-only row (one naming a case family) has no truth, so it never counts, said or not."""
    seen = {i for x in said for k, i in _points(lines, x) if k == "feature"} | {f.id for f in case.features if f.ring}
    return survivors(case, {f: case.truth[f] for f in seen if f in case.truth})


def _signs(lines: Lines, w: str, visit: Visit) -> Iterator[Problem]:
    if not visit.again or len(visit.request) < 2:
        return
    if not visit.again_signs:
        yield Problem(f"{w}.again", "again_signs_missing")
    yield from (Problem(f"{w}.again_signs[{i}]", "again_signs_span") for i, x in enumerate(visit.again_signs)
                if _points(lines, x) != _points(lines, visit.request[1]))


def check_grids(content: Content, cases: Mapping[str, Case]) -> Iterator[Problem]:
    lines = {x.id: x for x in content.lines}
    for i, visit in enumerate(content.visits):
        case = cases.get(visit.case or "")
        if visit.kind != "diagnosis" or case is None:
            continue
        yield from _signs(lines, f"visits[{i}]", visit)
        for field, said in paths(visit).items():
            left = standing(lines, case, said)
            if len(left) != case.standing_wanted:
                yield Problem(f"visits[{i}].{field}", "grid_open", left)
