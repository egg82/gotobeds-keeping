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
SUPPLY_DATES = "supply_dates"
INGREDIENT_WINDOW = "ingredient_window"
EMPTY_SLOT = "empty_slot"
WAIT_UNUSABLE = "wait_unusable"
DEADLINE_CLOSED = "deadline_closed"
SEALED_WORK_TAKEN = "sealed_work_taken"
OFFER_IMPOSSIBLE = "offer_impossible"
SOURCE_SHOWN = "source_shown"
BRANCH_REACHABLE = "branch_reachable"
WEATHER_STORY = "weather_story"
WAY_CLOSED = "way_closed"
SALTCOTE_COUNT = "saltcote_count"
CALLING_STOCK = "calling_stock"
ENDING_RULE = "ending_rule"
ENDING_FROZEN = "ending_frozen"
END_CARD = "end_card"
ROUTE_FLOOR = "route_floor"
SHOP_REACHED = "shop_reached"
CUSTOMER_ROUND = "customer_round"
CUSTOMER_REPEAT = "customer_repeat"
YEARS_AFTER_SHOWN = "years_after_shown"
LINE_TWICE = "line_twice"
ARRIVAL = "arrival"
HERALD_UNMET = "herald_unmet"
UNFILLED = "unfilled"
HISTORY_WRITTEN = "history_written"
EBBA_PACE = "ebba_pace"
NOT_COLLECTED = "not_collected"
NONE_OFFERED = "none_offered"
SQUEEZE_UNRULED = "squeeze_unruled"
INTRO_LATE = "intro_late"
INTRO_GREYED = "intro_greyed"
MARK_DENSITY = "mark_density"
REACH_FLOOR = "reach_floor"
PASS_OVER_WEEK = "pass_over_week"
ECHO_WEEK_UNMARKED = "echo_week_unmarked"
WORK_GUARANTEED = "work_guaranteed"
POOL_ECHOES = "pool_echoes"

NOT_CHECKED: dict[str, str] = {}
"""Invariants the simulator cannot check yet, each with why; printed on every run, never silently passed."""
CHECKED_NIGHTLY: dict[str, str] = {}
"""Invariants this run leaves to a nightly job, each with where it is checked; printed on every run beside
`NOT_CHECKED`."""


@dataclass(frozen=True)
class Violation:
    invariant: str
    detail: str
    """Ids and counts only."""
