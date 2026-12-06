"""The check on the Saltcote count: its day, then each child's `stands` (`when_checks.py` holds the other `when` checks)."""

from collections.abc import Iterator, Mapping

from ...engine import Calendar, Content
from ...minigames import ring
from ..problem import Problem
from ..unthreadings import Unthreading
from ..when_checks import UNSETTLED, beat_states, conditions, last_open, placed_days


def check_saltcote(content: Content, calendar: Calendar, threadings: Mapping[str, ring.Case],
                   unthreadings: Mapping[str, Unthreading]) -> tuple[Problem, ...]:
    """Every problem with the Saltcote count: its day, then each child in data order. The count is shown from its day on
    and must not change after it, so each child's `stands` is held to more than a visit's `when`: it names only beats,
    in settled states, each decided before the count day."""
    return tuple(_saltcote(content, calendar, threadings, unthreadings))


def _saltcote(content: Content, calendar: Calendar, threadings: Mapping[str, ring.Case],
              unthreadings: Mapping[str, Unthreading]) -> Iterator[Problem]:
    law = content.saltcote
    if law is None:
        return
    visits_on = content.assessor.visits_on if content.assessor is not None else None
    if visits_on is None or calendar.next_start(law.day - 1, visits_on) != law.day:
        yield Problem("saltcote.day", "not_visit_day")
    beats, days = {v.id for v in content.visits} | {s.id for s in content.scenes}, placed_days(content)
    for i, child in enumerate(law.children):
        where = f"saltcote.children[{i}]"
        if child.home is not None and child.home not in {s.id for s in content.scenes}:
            yield Problem(f"{where}.home", "unknown_id")
        elif child.home is not None and days.get(child.home, law.day) >= law.day:
            yield Problem(f"{where}.home", "home_after_count")
        for at, c in conditions(child.stands, f"{where}.stands"):
            if c.beat is None:
                yield Problem(at, "unsettled_state")
                continue
            if c.beat not in beats:
                yield Problem(f"{at}.beat", "unknown_id")
                continue
            can = beat_states(content, threadings, unthreadings, c.beat)
            for j, x in enumerate(c.states):
                if x not in can:
                    yield Problem(f"{at}.is[{j}]", "unknown_state")
                elif x in UNSETTLED:
                    yield Problem(f"{at}.is[{j}]", "unsettled_state")
            if c.beat not in days or last_open(content, c.beat, days[c.beat]) >= law.day:
                yield Problem(at, "decided_after_count")
