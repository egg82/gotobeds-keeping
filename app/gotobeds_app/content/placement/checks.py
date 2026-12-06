"""Every beat is placed once, by a day, a return, a riding, the book, the Assessor, Ebba's figure, an ending or the
ordinary customers' pool (the reasons: `content/__init__.py`), and a played day's skip line goes with `ends_arc`."""

from collections import Counter
from collections.abc import Iterator

from ...engine import Calendar, Content
from ..problem import Problem


def check_placement(content: Content) -> Iterator[Problem]:
    placed: list[tuple[str, str]] = []
    for i, d in enumerate(content.days.played):
        placed += [(f"days.played[{i}].{slot.value}[{j}]", b) for slot, ids in d.beats.items() for j, b in enumerate(ids)]
    placed += [(f"days.unplaced[{i}].beat", u.beat) for i, u in enumerate(content.days.unplaced)]
    placed += [(f"days.riding[{i}].scene", r.scene) for i, r in enumerate(content.days.riding)]
    placed += [(f"visits[{i}].returns", v.returns) for i, v in enumerate(content.visits) if v.returns is not None]
    placed += [("book.opening.scene", content.book.opening.scene)] if content.book.opening is not None else []
    if content.assessor is not None:
        placed += [(f"assessor.stages[{i}].scene", s.scene) for i, s in enumerate(content.assessor.stages)]
        placed += [("assessor.warning", content.assessor.warning)] if content.assessor.warning is not None else []
        placed += [("assessor.call", content.assessor.call)] if content.assessor.call is not None else []
    placed += [("figure.at_step", content.figure.at_step)] if content.figure is not None else []
    placed += [(f"customers.pool[{i}].visit", c.visit) for i, c in enumerate(content.customers.pool)] if content.customers else []
    if content.endings is not None:
        placed += [(f"endings.endings[{i}].scenes[{j}]", s) for i, e in enumerate(content.endings.endings)
                   for j, s in enumerate(e.scenes)]
        placed += [(f"endings.endings[{i}].card", e.card) for i, e in enumerate(content.endings.endings) if e.card]
    beats = [(f"visits[{i}]", v.id) for i, v in enumerate(content.visits)]
    beats += [(f"scenes[{i}]", s.id) for i, s in enumerate(content.scenes)]
    known = {b for _, b in beats}
    times = Counter(b for _, b in placed)
    yield from (Problem(w, "unknown_id") for w, b in placed if b not in known)
    yield from (Problem(w, "placed_twice") for w, b in beats if times[b] > 1)
    yield from (Problem(w, "unplaced") for w, b in beats if times[b] == 0)
    for i, d in enumerate(content.days.played):
        if d.ends_arc and d.skip_line is None:
            yield Problem(f"days.played[{i}]", "missing_skip_line")
        if not d.ends_arc and d.skip_line is not None:
            yield Problem(f"days.played[{i}].skip_line", "skip_line_without_ends_arc")


def check_quiet_thursday(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """No quiet day is a Thursday, the day the Assessor's stage is told (docs/decisions/days.md, "A quiet day is one
    whose own scene wants the morning to itself")."""
    for i, d in enumerate(content.days.played):
        if d.quiet and calendar.facts(d.day).weekday == "thursday":
            yield Problem(f"days.played[{i}].quiet", "quiet_on_thursday")
