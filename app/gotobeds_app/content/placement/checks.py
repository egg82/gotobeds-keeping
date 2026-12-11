"""Every beat is placed once, by a day, a return, a riding, the book, the Assessor, Ebba's figure, an ending (its scenes, card or
close) or the ordinary customers' pool (the reasons: `content/__init__.py`), a played day's skip line goes with `ends_arc`, no
daylight knot falls on a day a keeping is being taught (`_knots_apart`), a visit's `waits_until` is not before the day
it is placed on, every day a `played` calendar event holds before the ending day is played, and no echo pair rides a
heavy beat's day."""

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
        close = content.endings.close
        for part, groups in (("finale", close.finale), ("pool", close.pool)) if close is not None else ():
            placed += [(f"endings.close.{part}[{i}].scenes[{j}]", s) for i, g in enumerate(groups) for j, s in enumerate(g.scenes)]
    beats = [(f"visits[{i}]", v.id) for i, v in enumerate(content.visits)]
    beats += [(f"scenes[{i}]", s.id) for i, s in enumerate(content.scenes)]
    known = {b for _, b in beats}
    times = Counter(b for _, b in placed)
    yield from (Problem(w, "unknown_id") for w, b in placed if b not in known)
    yield from (Problem(w, "placed_twice") for w, b in beats if times[b] > 1)
    yield from (Problem(w, "unplaced") for w, b in beats if times[b] == 0)
    own = {b: d.day for d in content.days.played for ids in d.beats.values() for b in ids}
    yield from (Problem(f"visits[{i}].waits_until", "waits_before_own_day") for i, v in enumerate(content.visits)
                if v.waits_until is not None and v.id in own and v.waits_until < own[v.id])
    for i, d in enumerate(content.days.played):
        if d.ends_arc and d.skip_line is None:
            yield Problem(f"days.played[{i}]", "missing_skip_line")
        if not d.ends_arc and d.skip_line is not None:
            yield Problem(f"days.played[{i}].skip_line", "skip_line_without_ends_arc")
    yield from _knots_apart(content)


def _played_days(content: Content) -> dict[str, int]:
    return {b: d.day for d in content.days.played for ids in d.beats.values() for b in ids}


def _knots_apart(content: Content) -> Iterator[Problem]:
    """`knot_in_keeping_window` at `visits[i]` for a visit whose reply ties a daylight knot and that stands on a played
    day from the day a visit asks for a threaded keeping (a reply that `works` a ring with a `threading`) through its
    `due_in_days`: the night that teaches the closed ring is never also the day of the open thread."""
    day = _played_days(content)
    threaded = {r.id for r in content.rings if r.threading is not None}
    windows = [(day[v.id], day[v.id] + (v.due_in_days or 0)) for v in content.visits
               if v.id in day and any(r.works in threaded for r in v.on_outcome.values())]
    for i, v in enumerate(content.visits):
        if v.id in day and any(r.daylight is not None and r.daylight.kind == "knot" for r in v.on_outcome.values()) \
                and any(lo <= day[v.id] <= hi for lo, hi in windows):
            yield Problem(f"visits[{i}]", "knot_in_keeping_window")


def check_quiet_thursday(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """No quiet day is a Thursday, the day the Assessor's stage is told (docs/decisions/days.md, "A quiet day is one
    whose own scene wants the morning to itself")."""
    for i, d in enumerate(content.days.played):
        if d.quiet and calendar.facts(d.day).weekday == "thursday":
            yield Problem(f"days.played[{i}].quiet", "quiet_on_thursday")


def check_played_events(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """`event_day_unplayed` at `calendar.events[i]`, detail the day, for each day before the ending day that a `played`
    event holds and no played day stands on (docs/decisions/days.md, "Every played day is worth playing")."""
    if content.endings is None:
        return
    played = {d.day for d in content.days.played}
    for i, e in enumerate(calendar.events):
        if e.played:
            for day in range(1, content.endings.day):
                if day not in played and e.when.holds(calendar.date_of(day)):
                    yield Problem(f"calendar.events[{i}]", "event_day_unplayed", (str(day),))


def check_echo_not_heavy(content: Content) -> Iterator[Problem]:
    """`echo_on_heavy_day` at `days.played[i].echo_pair` for a day carrying an echo pair that also places a heavy beat:
    an echo never rides a heavy beat's day."""
    heavy = content.heavy_beats
    for i, d in enumerate(content.days.played):
        if d.echo_pair and heavy & {b for beats in d.beats.values() for b in beats}:
            yield Problem(f"days.played[{i}].echo_pair", "echo_on_heavy_day")


def check_days(content: Content, calendar: Calendar) -> Iterator[Problem]:
    """The per-day placement checks that need the calendar or the beats' kinds."""
    yield from check_quiet_thursday(content, calendar)
    yield from check_played_events(content, calendar)
    yield from check_echo_not_heavy(content)
