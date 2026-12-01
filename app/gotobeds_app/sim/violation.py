"""What the simulator reports: a broken invariant, and the invariants it cannot check yet."""

from dataclasses import dataclass

WAIT_PREVIEW = "wait_preview"
END_SLOT_PREVIEW = "end_slot_preview"
WAITABLE_LISTING = "waitable_listing"
CASE_SOLVES = "case_solves"
CALENDAR_DATES = "calendar_dates"
NO_SOFTLOCK = "no_softlock"
REPLAY = "replay"
MAKE_SHOWN = "make_shown"
CHAPTER_SKIP = "chapter_skip"
NIGHT_WORK_SHOWN = "night_work_shown"

NOT_CHECKED: dict[str, str] = {
    "ingredient_window": "there is no supply calendar yet, so no ingredient has a window to arrive in",
}
"""Invariants the simulator cannot check yet, each with why; printed on every run, never silently passed."""


@dataclass(frozen=True)
class Violation:
    invariant: str
    detail: str
    """Ids and counts only."""
