"""A chapter skip never runs with anything open, only follows an arc's end, never passes a played day, and comes true
exactly when the end-slot preview shows it."""

from gotobeds_app.engine import EndSlotPreview, Slot, State, World

from .violation import CHAPTER_SKIP, Violation


def _due(before: State, world: World, visit: str) -> int | None:
    opened = next((o for o in before.ledger if o.visit == visit), None)
    if opened is not None:
        return opened.due
    found = next((v for v in world.content.visits if v.id == visit), None)
    return None if found is None or found.due_in_days is None else before.day + found.due_in_days


def _left_open(before: State, after: State, world: World) -> list[str]:
    """The commissions open as the day after the night began: still on the ledger, or lapsed by the skip."""
    lapsed = [b for b, r in after.results[len(before.results):] if r == "none"]
    late = [b for b in lapsed if (_due(before, world, b) or 0) > before.day]
    return [o.visit for o in after.ledger] + late


def _against_rules(before: State, after: State, world: World) -> list[str]:
    played = world.content.days.played
    arc = next((d for d in reversed(played) if d.day <= before.day), None)
    ahead = next((d.day for d in played if d.day > before.day), None)
    found: list[str] = []
    if before.slot is not Slot.NIGHT:
        found.append(f"a skip ran from the {before.slot.value}")
    if arc is None or not arc.ends_arc:
        found.append(f"a skip ran on day {before.day}, which follows no arc's end")
    if ahead != after.day:
        found.append(f"a skip landed on day {after.day}, not the next played day {ahead}")
    return found


def check_skip(before: State, after: State, preview: EndSlotPreview, world: World) -> list[Violation]:
    """`after` is the state `EndSlot` reached from `before`, with `preview` taken first. Any landing past the next day is
    a skip: it must leave nothing open, follow an arc's end from the night, land on the next played day, and be the skip
    the preview showed, day for day, with a line; a preview showing a skip that did not run is red too."""
    jumped = after.day > before.day + 1
    shown = [d.day for d in preview.skipped]
    if not jumped:
        return [Violation(CHAPTER_SKIP, f"a skip of {len(shown)} days was shown and did not run")] if shown else []
    found = [Violation(CHAPTER_SKIP, f"a skip ran with {sorted(_left_open(before, after, world))} open")
             ] if _left_open(before, after, world) else []
    found += [Violation(CHAPTER_SKIP, why) for why in _against_rules(before, after, world)]
    if shown != list(range(before.day + 1, after.day)):
        found.append(Violation(CHAPTER_SKIP, f"{after.day - before.day - 1} days skipped, {len(shown)} shown"))
    if preview.skip_line is None:
        found.append(Violation(CHAPTER_SKIP, "a skip ran with no line shown"))
    return found
