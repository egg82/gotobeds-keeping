"""The shop's one line for days that pass unplayed (docs/decisions/days.md, "Every played day is worth playing"): how
many, a feast among them, and what the calendar's events did on them, each said by an authored fragment
(`counter/days_passed.json`, `engine/content/kinds/days_passed.py`) picked by event id and count, filled and joined. The facts
are read off the state after the command, so the chalk and the Assessor's visits on the passed days are what replay
gives; nothing here is stored in the save."""

from collections.abc import Callable, Mapping

from .... import engine
from ....engine.content.kinds.days_passed import ASSESSOR_CASES, CHALK_CASES, DaysPassed, EventLines, cases_of
from ...line_views import LineView, SpanView, line_view, speaker_view

LINE_ID = "days_passed"
"""The id the composed line is sent under: it is made of fragments, so it is no line of the content's own."""


def _day(facts: engine.DayFacts) -> str:
    return facts.weekday.capitalize()


def _feast(facts: engine.DayFacts) -> str:
    return "" if facts.feast is None else facts.feast.name


def _counted(lines: Mapping[str, str], days: list[engine.DayFacts],
             name: Callable[[engine.DayFacts], str]) -> tuple[str, dict[str, str]]:
    """Once, twice or more, each told by `name` (the weekday, or a feast's name) where the fragment says it."""
    if len(days) == 1:
        return lines["one"], {"weekday": _day(days[0]), "feast": _feast(days[0])}
    return lines["two" if len(days) == 2 else "many"], {"first": name(days[0]), "last": name(days[-1])}


def _chalk(e: EventLines, days: list[engine.DayFacts], state: engine.State, world: engine.World) -> tuple[str, dict[str, str]]:
    on = {d.day for d in days}
    stuck = [r.stuck for r in engine.readings(state, world) or () if r.day in on]
    fill = {"weekday": _day(days[0])}
    if not any(stuck):
        return e.lines["moved" if len(stuck) == 1 else "moved_every"], fill
    if all(stuck):
        return e.lines["still" if len(stuck) == 1 else "still_every"], fill
    return e.lines["still_then_moved" if stuck[0] and not any(stuck[1:]) else "mixed"], fill


def _assessor(e: EventLines, days: list[engine.DayFacts], state: engine.State, world: engine.World,
              passed: DaysPassed) -> tuple[str, dict[str, str]] | None:
    on = {d.day for d in days}
    visits = [c for c in engine.calls(state, world) if c.day in on]
    idle = [c for c in visits if c.stage is None]
    if not idle:
        return None
    fill = {"weekday": _day(days[0]), "times": passed.number(len(idle))}
    if len(idle) == 1:
        return e.lines["idle"], fill
    return e.lines["idle_every" if len(idle) == len(visits) else "idle_some"], fill


def _event(e: EventLines, passed_days: list[engine.DayFacts], state: engine.State,
           world: engine.World) -> tuple[str, dict[str, str]] | None:
    passed = world.content.days_passed
    assert passed is not None
    days = [d for d in passed_days if any(m.id == e.event for m in d.events)]
    if not days or (e.met is not None and e.met not in engine.met(state)):
        return None
    water, law = world.calendar.water, world.content.assessor
    kind = cases_of(e.event, None if water is None else water.read_on, None if law is None else law.visits_on)
    if kind == CHALK_CASES:
        return _chalk(e, days, state, world)
    if kind == ASSESSOR_CASES:
        return _assessor(e, days, state, world, passed)
    return _counted(e.lines, days, _day)


def _opener(passed: DaysPassed, days: list[engine.DayFacts]) -> tuple[str, dict[str, str]]:
    """How many days went by, or the feast when it was the one day."""
    if len(days) > 1:
        return passed.many, {"count": passed.number(len(days))}
    return (passed.one, {}) if days[0].feast is None else (passed.feasts["only"], {"feast": _feast(days[0])})


def _feasts(passed: DaysPassed, days: list[engine.DayFacts]) -> list[tuple[str, dict[str, str]]]:
    feasts = [d for d in days if d.feast is not None]
    return [_counted(passed.feasts, feasts, _feast)] if feasts and len(days) > 1 else []


def _said(world: engine.World, state: engine.State, line: str, fills: dict[str, str]) -> str:
    return "".join(s.text for s in line_view(world.content, line, state, fills).spans)


def _sentence(text: str) -> str:
    return f"{text[:1].upper()}{text[1:]}."


def days_passed_line(state: engine.State, world: engine.World, days: list[engine.DayFacts]) -> LineView | None:
    """The line for `days` passed, as `state` (after the command) reads them; None when no day passed or the content
    has no fragments."""
    passed = world.content.days_passed
    if passed is None or not days:
        return None
    opener = _opener(passed, days)
    clauses = _feasts(passed, days)
    clauses += [c for e in passed.events if (c := _event(e, days, state, world)) is not None]
    said = [_said(world, state, line, fills) for line, fills in clauses]
    sentences = [_said(world, state, *opener)] + [passed.joiner.join(said[i:i + 2]) for i in range(0, len(said), 2)]
    text = " ".join(_sentence(s) for s in sentences)
    return LineView(id=LINE_ID, speaker=speaker_view(world.content, "shop"), mood="neutral",
                    spans=[SpanView(text=text, points_at=[], cue=None)])
