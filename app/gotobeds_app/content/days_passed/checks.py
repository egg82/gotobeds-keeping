"""The fragments the shop's line for days passed is made of (`engine/content/kinds/days_passed.py`; composed by
`api/views/days/passed.py`):

- `unknown_id` at `days_passed.counts.<case>`, `days_passed.feasts.<case>`, `days_passed.rings.<case>`, `days_passed.when.<case>`,
  `days_passed.events[i].lines.<case>[j]` (no
  such line), `days_passed.events[i].event` (no such calendar event), `days_passed.events[i].met` (no such villager)
  or `days_passed.events[i].outranks` (no such event among the fragments).
- `unknown_id` at `days_passed.story_events[i].line` (no such line) or `days_passed.story_events[i].beat` (no such visit or scene),
  and `no_feast` at `days_passed.story_events[i].day` (the day holds no feast for the line to say).
- `unknown_id` at `days_passed.vignettes[i].line`, `days_passed.passages[i].lines[j]` and `days_passed.winter` (no such line).
- `missing_winter` at `days_passed`: passages without the `winter` line that opens their composed line.
- `not_shop` at a fragment's path: every fragment is said in the shop's voice.
- `wrong_cases` at `days_passed.counts`, `days_passed.feasts`, `days_passed.rings`, `days_passed.when` or `days_passed.events[i].lines`:
  the cases named are not exactly the ones needed (`COUNT_CASES`, `COUNTED_CASES`, `RING_CASES`, `WHEN_CASES`, or the event's kind by `cases_of`), so no fact can go
  unsaid and no fragment go unused; at `days_passed.events[i].long`: a case the event's kind has not.
- The winter passages' own checks (`passage_checks.py`)."""

from collections.abc import Iterator

from ...engine import Calendar, Content
from ...engine.content.kinds.days_passed import COUNT_CASES, COUNTED_CASES, RING_CASES, WHEN_CASES, cases_of
from ..problem import Problem
from .passage_checks import check_passages


def fragments(content: Content) -> list[tuple[str, str]]:
    """Every fragment as (where, line id)."""
    passed = content.days_passed
    if passed is None:
        return []
    out = [(f"days_passed.counts.{k}", x) for k, x in passed.counts.items()]
    out += [(f"days_passed.feasts.{k}", x) for k, x in passed.feasts.items()]
    out += [(f"days_passed.rings.{k}", x) for k, x in passed.rings.items()]
    out += [(f"days_passed.when.{k}", x) for k, x in passed.when.items()]
    out += [(f"days_passed.vignettes[{i}].line", v.line) for i, v in enumerate(passed.vignettes)]
    out += [(f"days_passed.story_events[{i}].line", e.line) for i, e in enumerate(passed.story_events)]
    out += [(f"days_passed.passages[{i}].lines[{j}]", x.line) for i, p in enumerate(passed.passages) for j, x in enumerate(p.lines)]
    out += [] if passed.winter is None else [("days_passed.winter", passed.winter)]
    return out + [(f"days_passed.events[{i}].lines.{k}[{j}]", x) for i, e in enumerate(passed.events)
                  for k, bag in e.lines.items() for j, x in enumerate(bag)]


def check_days_passed(content: Content, calendar: Calendar) -> Iterator[Problem]:
    yield from check_passages(content, calendar)
    passed = content.days_passed
    if passed is None:
        return
    if passed.passages and passed.winter is None:
        yield Problem("days_passed", "missing_winter")
    speakers = {x.id: x.speaker for x in content.lines}
    for where, line in fragments(content):
        if line not in speakers:
            yield Problem(where, "unknown_id")
        elif speakers[line] != "shop":
            yield Problem(where, "not_shop")
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    for i, e in enumerate(passed.story_events):
        if e.beat not in beats:
            yield Problem(f"days_passed.story_events[{i}].beat", "unknown_id")
        if calendar.facts(e.day).feast is None:
            yield Problem(f"days_passed.story_events[{i}].day", "no_feast")
    events = {e.id for e in calendar.events}
    villagers = {v.id for v in content.villagers}
    chalked_on = None if calendar.water is None else calendar.water.read_on
    assessed_on = None if content.assessor is None else content.assessor.visits_on
    for where, named, needed in (("counts", passed.counts, COUNT_CASES), ("feasts", passed.feasts, COUNTED_CASES),
                                 ("rings", passed.rings, RING_CASES), ("when", passed.when, WHEN_CASES)):
        if set(named) != set(needed):
            yield Problem(f"days_passed.{where}", "wrong_cases")
    for i, e in enumerate(passed.events):
        if e.event not in events:
            yield Problem(f"days_passed.events[{i}].event", "unknown_id")
        if e.met is not None and e.met not in villagers:
            yield Problem(f"days_passed.events[{i}].met", "unknown_id")
        if not set(e.outranks) <= {x.event for x in passed.events}:
            yield Problem(f"days_passed.events[{i}].outranks", "unknown_id")
        cases = set(cases_of(e.event, chalked_on, assessed_on))
        if set(e.lines) != cases:
            yield Problem(f"days_passed.events[{i}].lines", "wrong_cases")
        if not set(e.long) <= cases:
            yield Problem(f"days_passed.events[{i}].long", "wrong_cases")
