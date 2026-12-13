"""A load-time check's finding (the reasons and their `where` paths: `content/__init__.py`)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    where: str
    reason: str
    detail: tuple[str, ...] = ()
    """For `case_fails`, the `check_case` failure codes; for `not_offered_in_time`, the ingredient ids short; for
    `event_day_unplayed`, the day; for `arrival_entrances`, how many lines of the arrival `enters`; for `same_answer` and
    `stale_repeats`, the other case's id; for `let_go_unkeyed`, the beat that lets go; for `let_go_unplayed`, that beat and
    the outcome it burns to; otherwise empty."""
