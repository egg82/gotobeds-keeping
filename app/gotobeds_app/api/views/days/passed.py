"""The shop's one line for days that pass unplayed (docs/decisions/days.md, "Every played day is worth playing"): how
long, a feast among them, what the calendar's events did on them, and once an ending is fixed the rings that hold in
place of the chalk, each said by an authored fragment
(`counter/days_passed.json`, `engine/content/kinds/days_passed.py`) picked by event id and count (an event's fact is a bag of
wordings, one picked by the week it fell in), filled and joined into
the feasts' sentence and a sentence for each event. The facts are read off the state after the command, so the chalk and the Assessor's visits on
the passed days are what replay gives; nothing here is stored in the save."""

from collections.abc import Callable

from .... import engine
from ....engine.content.kinds.days_passed import (
    ASSESSOR_CASES, CHALK_CASES, LONG_PASS, MONTHS_PAST, DaysPassed, EventLines, cases_of,
)
from ...line_views import LineView, SpanView, line_view, speaker_view
from .passage import passage_of
from .story import story_events

LINE_ID = "days_passed"
"""The id the composed line is sent under: it is made of fragments, so it is no line of the content's own."""

WEEK = 7

Said = tuple[str, dict[str, str]]
"""A fragment's case or line id, and what fills its spans."""


def _day(facts: engine.DayFacts) -> str:
    return facts.weekday.capitalize()


def _feast(facts: engine.DayFacts) -> str:
    return "" if facts.feast is None else facts.feast.name


def _counted(days: list[engine.DayFacts], name: Callable[[engine.DayFacts], str]) -> Said:
    """Once, twice or more, each told by `name` (the weekday, or a feast's name) where the fragment says it."""
    if len(days) == 1:
        return "one", {"weekday": _day(days[0]), "feast": _feast(days[0])}
    return "two" if len(days) == 2 else "many", {"first": name(days[0]), "last": name(days[-1])}


def _chalk(days: list[engine.DayFacts], state: engine.State, world: engine.World) -> Said:
    on = {d.day for d in days}
    seen = [r for r in engine.readings(state, world) or () if r.day in on]
    stuck = [r.stuck for r in seen]
    passed = world.content.days_passed
    assert passed is not None
    fill = {"weekday": _day(days[0]), "when": _said(world, state, passed.when["passed"], {"weekday": _day(days[0])})}
    if not any(stuck):
        if any(r.named for r in seen):
            return "named", fill
        return "moved" if len(stuck) == 1 else "moved_every", fill
    if all(stuck):
        return "still" if len(stuck) == 1 else "still_every", fill
    return "still_then_moved" if stuck[0] and not any(stuck[1:]) else "mixed", fill


def _assessor(days: list[engine.DayFacts], state: engine.State, world: engine.World) -> Said | None:
    on = {d.day for d in days}
    visits = [c for c in engine.calls(state, world) if c.day in on]
    idle = [c for c in visits if c.stage is None]
    if not idle:
        return None
    return "idle_every" if len(visits) > 1 and len(idle) == len(visits) else "idle", {"weekday": _day(next(d for d in days if d.day == idle[0].day))}


def bagged(state: engine.State, e: EventLines, case: str, day: int) -> str:
    """The wording of the event's fact for `case`, from its bag: the pick for the week `day` falls in, a seeded shuffle
    bag per case (`engine.nth`), so a save hears every wording once before any repeats, and the same pass always says the
    same one. `day` is the first of the passed days the event fell on."""
    return engine.nth(state.seed, f"days_passed.{e.event}.{case}", day // WEEK, e.lines[case])


def _event(e: EventLines, passed_days: list[engine.DayFacts], later: int, state: engine.State,
           world: engine.World) -> tuple[Said, int] | None:
    """The event's fragment for the days: its line id and fills, and the first day it fell on; None when it held on none
    of them, names someone not yet met, or is not among its `long` cases over a long pass."""
    days = [d for d in passed_days if any(m.id == e.event for m in d.events)]
    if not days or (e.met is not None and e.met not in engine.met(state)):
        return None
    water, law = world.calendar.water, world.content.assessor
    kind = cases_of(e.event, None if water is None else water.read_on, None if law is None else law.visits_on)
    said = (_chalk(days, state, world) if kind == CHALK_CASES else _assessor(days, state, world)
            if kind == ASSESSOR_CASES else _counted(days, _day))
    if said is None or (later > LONG_PASS and said[0] not in e.long):
        return None
    return (bagged(state, e, said[0], days[0].day), said[1]), days[0].day


def _rings(passed: DaysPassed, days: list[engine.DayFacts], state: engine.State) -> Said | None:
    """Once an ending is fixed, the rings whose `due` fell on the days: they hold, since the ending freezes the wall."""
    on = {d.day for d in days}
    held = [h for h in state.wall if h.due is not None and h.due in on]
    if state.ending is None or not held:
        return None
    return passed.rings["one" if len(held) == 1 else "many"], {}


def _opener(passed: DaysPassed, days: list[engine.DayFacts], later: int) -> Said:
    """How long ago the next played day is: the next day, days, or months past `MONTHS_PAST` days. "Quiet" only when no
    day passed carried a calendar event, and not for the next day; it counts the days that went unplayed, not the date
    difference: "A quiet Wednesday has passed", "Two quiet days have passed"."""
    if later == 1:
        return passed.counts["day"], {}
    if later <= MONTHS_PAST and not any(d.events for d in days):
        if len(days) == 1:
            return passed.counts["day_quiet"], {"weekday": _day(days[0])}
        return passed.counts["days_quiet"], {"count": passed.number(len(days))}
    if later <= MONTHS_PAST:
        return passed.counts["days"], {"count": passed.number(later)}
    whole, by = passed.months(later)
    unit = "month" if whole == 1 else "months"
    case = "nearly_months" if by == "nearly" else f"{unit}_over" if by == "over" else unit
    return passed.counts[case], {"count": passed.number(whole)}


def _feasts(passed: DaysPassed, days: list[engine.DayFacts], told: tuple[str, ...], stories: set[int]) -> list[Said]:
    """The feasts among `days`, less those a winter passage `told` and those on a day a story event says."""
    feasts = [d for d in days if d.feast is not None and d.feast.id not in told and d.day not in stories]
    if not feasts:
        return []
    case, fills = _counted(feasts, _feast)
    return [(passed.feasts[case], fills)]


def _said(world: engine.World, state: engine.State, line: str, fills: dict[str, str]) -> str:
    return "".join(s.text for s in line_view(world.content, line, state, fills).spans)


def _sentence(text: str) -> str:
    return f"{text[:1].upper()}{text[1:]}."


def _sentences(passed: DaysPassed, opener: str | None, joined: list[tuple[str, str]],
               alone: list[tuple[EventLines, int, str]], stories: list[str]) -> list[str]:
    """The opener on its own (when there is one), then the facts: the fragments that are not `alone` in one sentence
    (less any an `alone` event `outranks`), then each `alone` event's own, in the calendar order of the day it first
    fell on, so a Thursday said after a Saturday never reads as the Thursday that follows."""
    outranked = {x for event, _, _ in alone for x in event.outranks}
    facts = [text for of, text in joined if of not in outranked]
    own = [text for event, _, text in sorted(alone, key=lambda a: a[1]) if event.event not in outranked]
    sentences = [*([passed.listed(facts)] if facts else []), *stories, *own]
    return sentences if opener is None else [opener, *sentences]


def days_passed_line(state: engine.State, world: engine.World, days: list[engine.DayFacts], later: int,
                     opener: bool = True) -> LineView | None:
    """The line for `days` passed, as `state` (after the command) reads them, `later` days before the day play lands
    on (the date difference, so one more than the days between for a skip); None when no day passed or the content has
    no fragments. Without the `opener` ("Three days have passed.") it is the facts alone, None when the days carry none: the
    End sheet's button already says where play lands. The feasts a winter passage tells are left out (`passage.py`)."""
    passed = world.content.days_passed
    if passed is None or not days:
        return None
    passage = passage_of(state, world, days)
    named = story_events(state, world)
    stories = {d.day: d for d in days if d.day in named and d.feast is not None}
    joined = [("", _said(world, state, *f)) for f in _feasts(passed, days, () if passage is None else passage.feasts, set(stories))]
    said_stories = [_said(world, state, named[day].line, {"feast": _feast(facts)}) for day, facts in stories.items()]
    alone: list[tuple[EventLines, int, str]] = []
    rings = _rings(passed, days, state)
    on = {d.day for d in days}
    vignettes = [v.line for v in passed.vignettes if v.day in on]
    chalked_on = None if world.calendar.water is None else world.calendar.water.read_on
    for e in passed.events:
        quiet = (rings is not None or bool(vignettes)) and e.event == chalked_on
        found = None if quiet else _event(e, days, later, state, world)
        if found is None:
            continue
        said, day = found
        if e.alone:
            alone.append((e, day, _said(world, state, *said)))
        else:
            joined.append((e.event, _said(world, state, *said)))
    if rings is not None:
        joined.append(("", _said(world, state, *rings)))
    joined += [("", _said(world, state, line, {})) for line in vignettes]
    start = None if not opener else _said(world, state, passed.winter, {}) if passage is not None and passed.winter else _said(world, state, *_opener(passed, days, later))
    sentences = _sentences(passed, start, joined, alone, said_stories)
    if not sentences:
        return None
    return _line(world, " ".join(_sentence(s) for s in sentences), passage is not None)


def chalk_landed(state: engine.State, world: engine.World) -> LineView | None:
    """The chalk's fact for a reading on `state.day`, the day play lands on, said as a pass says it (#977) but on the day
    being played: its `when` is the slot play lands in ("This morning"), never the weekday. None on a day with no
    reading, or once an ending is fixed (the wall holds, and the chalk bears on nothing)."""
    passed, water = world.content.days_passed, world.calendar.water
    if passed is None or water is None or state.ending is not None:
        return None
    chalk = next((e for e in passed.events if e.event == water.read_on), None)
    found = None if chalk is None else _event(chalk, [engine.day_facts(state, world, state.day)], 1, state, world)
    if found is None:
        return None
    line, fills = found[0]
    today = _said(world, state, passed.when[state.slot.value], {})
    return _line(world, _sentence(_said(world, state, line, {**fills, "when": today})), False)


def _line(world: engine.World, text: str, winter: bool) -> LineView:
    return LineView(id=LINE_ID, speaker=speaker_view(world.content, "shop"), mood="neutral",
                    spans=[SpanView(text=text, points_at=[], cue=None)], winter=True if winter else None)
