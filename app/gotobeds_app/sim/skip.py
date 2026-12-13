"""Days passed without play: they pass only with nothing open, the days whose mornings are slept through first excepted
(such a day passes slot by slot when nothing in it can be done, and work due by then may lapse), the end-slot preview shows them first, day for day, the
line they end on is an arc's end's own (or none, and the server composes one from what passed), and they never pass the first
day of a renewable ring's slack window: a renewal is a decision, so that day is played. Once an ending is fixed the ledger and the
wall are frozen and nothing is open, so neither rule holds a skip back (docs/decisions/endings.md, "Once an ending is
fixed, play is its own scenes")."""

from gotobeds_app.engine import EndSlotPreview, State, World

from .story.endings import fixed_day

from .violation import CHAPTER_SKIP, Violation


def _due(before: State, world: World, visit: str) -> int | None:
    opened = next((o for o in before.ledger if o.visit == visit), None)
    if opened is not None:
        return opened.due
    found = next((v for v in world.content.visits if v.id == visit), None)
    return None if found is None or found.due_in_days is None else before.day + found.due_in_days


def _left_open(before: State, after: State, world: World) -> list[str]:
    """The commissions open as the first day passed whose morning was not slept through began: still on the ledger, or
    lapsed on or after that day. None when every day passed was slept through."""
    awake = before.day + 1
    while awake < after.day and awake in after.slept:
        awake += 1
    if awake == after.day:
        return []
    lapsed = [b for b, r in after.results[len(before.results):] if r == "none"]
    late = [b for b in lapsed if (_due(before, world, b) or 0) >= awake]
    return [o.visit for o in after.ledger] + late


def _line_of_an_arc(preview: EndSlotPreview, world: World) -> bool:
    return preview.skip_line is None or any(d.ends_arc and d.skip_line == preview.skip_line for d in world.content.days.played)


def check_skip(before: State, after: State, preview: EndSlotPreview, world: World) -> list[Violation]:
    """`after` is the state `EndSlot` reached from `before`, with `preview` taken first. Any landing past the next day
    passed days without play: it must leave nothing open, be the days the preview showed, and end on an arc's line or
    none; a preview showing days that did not pass is red too."""
    jumped = after.day > before.day + 1
    shown = [d.day for d in preview.skipped]
    if not jumped:
        return [Violation(CHAPTER_SKIP, f"a skip of {len(shown)} days was shown and did not run")] if shown else []
    still = before.ending is not None
    found = [Violation(CHAPTER_SKIP, f"a skip ran with {sorted(_left_open(before, after, world))} open")
             ] if not still and _left_open(before, after, world) else []
    if shown != list(range(before.day + 1, after.day)):
        found.append(Violation(CHAPTER_SKIP, f"{after.day - before.day - 1} days skipped, {len(shown)} shown"))
    if not _line_of_an_arc(preview, world):
        found.append(Violation(CHAPTER_SKIP, "a skip ended on a line no arc's end names"))
    until = min(after.day, fixed_day(after, world) or after.day)
    crossed = [] if still else [h.ring for h in before.wall if h.due is not None and not h.let_lapse
                               and before.day < h.due < until]
    if crossed:
        found.append(Violation(CHAPTER_SKIP, f"a skip passed the first slack day of {crossed}"))
    return found
