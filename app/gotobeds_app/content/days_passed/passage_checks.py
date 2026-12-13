"""The checks on the winter passages (`engine/content/kinds/passages.py`), across the endings, the placement and the
calendar:

- `unknown_id` at `days_passed.passages[i].ending` (no such ending), `.herald` (no such scene), `.feasts[j]` and
  `.lines[j].feast` (no such calendar feast); a passage's lines are fragments (`checks.py`: `unknown_id`, `not_shop`).
- `herald_unplaced` at `.herald` for a herald not placed on the ending day, and `herald_unkeyed` there for one whose
  `when` does not key on the passage's ending.
- `wrong_landing` at `.day` for a day that is not where the ending's jump lands: the first day after the ending day
  that a scene keyed on it is placed on.
- `feast_untold` at `.feasts[j]` for a feast left out of the composed line that no line of the passage tells (`feast`),
  and `bad_value` at `.lines[j].feast` for a line telling a feast the passage does not leave out.
- `missing_passage` at `endings.endings[i]` for an ending that jumps with no passage; `no_jump` at
  `days_passed.passages[i]` for a passage on an ending that does not jump."""

from collections.abc import Iterator

from ...engine import Calendar, Content
from ..problem import Problem
from ..when_checks import placed_days


def landings(content: Content) -> dict[str, int]:
    """Each ending that jumps, and the first day after the ending day that a scene keyed on it is placed on."""
    endings = content.endings
    if endings is None:
        return {}
    placed, out = placed_days(content), dict[str, int]()
    for s in content.scenes:
        day = placed.get(s.id)
        if s.when is None or day is None or day <= endings.day:
            continue
        for ending in {c.ending for c in s.when.conditions if c.ending is not None}:
            out[ending] = min(day, out.get(ending, day))
    return out


def check_passages(content: Content, calendar: Calendar) -> Iterator[Problem]:
    passed, endings = content.days_passed, content.endings
    passages = () if passed is None else passed.passages
    if endings is None:
        return
    jumps, placed = landings(content), placed_days(content)
    scenes = {s.id: s for s in content.scenes}
    feasts = {f.id for f in calendar.feasts}
    ids = {e.id for e in endings.endings}
    for i, p in enumerate(passages):
        where = f"days_passed.passages[{i}]"
        if p.ending not in ids:
            yield Problem(f"{where}.ending", "unknown_id")
        elif p.ending not in jumps:
            yield Problem(where, "no_jump")
        elif p.day != jumps[p.ending]:
            yield Problem(f"{where}.day", "wrong_landing")
        herald = scenes.get(p.herald)
        if herald is None:
            yield Problem(f"{where}.herald", "unknown_id")
        elif placed.get(p.herald) != endings.day:
            yield Problem(f"{where}.herald", "herald_unplaced")
        elif herald.when is None or all(c.ending != p.ending for c in herald.when.conditions):
            yield Problem(f"{where}.herald", "herald_unkeyed")
        told = {x.feast for x in p.lines}
        for j, f in enumerate(p.feasts):
            if f not in feasts:
                yield Problem(f"{where}.feasts[{j}]", "unknown_id")
            elif f not in told:
                yield Problem(f"{where}.feasts[{j}]", "feast_untold")
        for j, x in enumerate(p.lines):
            if x.feast is not None and x.feast not in feasts:
                yield Problem(f"{where}.lines[{j}].feast", "unknown_id")
            elif x.feast is not None and x.feast not in p.feasts:
                yield Problem(f"{where}.lines[{j}].feast", "bad_value")
    covered = {p.ending for p in passages}
    for i, e in enumerate(endings.endings):
        if e.id in jumps and e.id not in covered:
            yield Problem(f"endings.endings[{i}]", "missing_passage")
