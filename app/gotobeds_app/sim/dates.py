"""Every calendar date a preview shows holds: the day shown is the day reached, as the save plays the calendar (with the
closures keyed to its ending)."""

from gotobeds_app.engine import DayFacts, EndSlotPreview, Slot, State, WaitPreview, World, day_facts

from .violation import CALENDAR_DATES, Violation


def _holds(facts: DayFacts, target: str) -> bool:
    return (facts.feast is not None and facts.feast.id == target) or any(e.id == target for e in facts.events)


def _facts_hold(state: State, world: World, shown: DayFacts) -> list[Violation]:
    if day_facts(state, world, shown.day) != shown:
        return [Violation(CALENDAR_DATES, f"the facts shown for day {shown.day} are not the calendar's")]
    return []


def check_wait_dates(before: State, preview: WaitPreview, world: World) -> list[Violation]:
    """The days a wait passes run from today to the day before the arrival with no gap, each as the calendar gives it;
    the arrival day holds the target and the day before it does not start it."""
    days = preview.days
    found: list[Violation] = [v for d in (*days, preview.arrives) for v in _facts_hold(before, world, d)]
    if [d.day for d in days] != list(range(before.day, preview.arrives.day)):
        found.append(Violation(CALENDAR_DATES, f"the days shown are not today through the day before day {preview.arrives.day}"))
    if not _holds(preview.arrives, preview.target):
        found.append(Violation(CALENDAR_DATES, f"the arrival day {preview.arrives.day} does not hold the target"))
    if days and _holds(days[-1], preview.target):
        found.append(Violation(CALENDAR_DATES, f"the day before the arrival, {days[-1].day}, already held the target"))
    return found


def check_end_slot_date(before: State, preview: EndSlotPreview, world: World) -> list[Violation]:
    """An end of slot lands later than where it starts: a later slot today, or a later day with every day between it
    and today shown as passed, each as the calendar gives it."""
    found = [v for d in (*preview.skipped, preview.arrives) for v in _facts_hold(before, world, d)]
    arrives, order = preview.arrives.day, list(Slot)
    if arrives == before.day and order.index(preview.next_slot) <= order.index(before.slot):
        found.append(Violation(CALENDAR_DATES, f"ending the {before.slot.value} lands on the {preview.next_slot.value} of the same day"))
    if arrives < before.day or [d.day for d in preview.skipped] != list(range(before.day + 1, arrives)):
        found.append(Violation(CALENDAR_DATES, f"ending the {before.slot.value} shows day {arrives} with {len(preview.skipped)} days between"))
    return found
