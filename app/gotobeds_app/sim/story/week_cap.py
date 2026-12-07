"""No stretch of passed days runs past a week before Martinmas (docs/decisions/days.md, "Every played day is worth
playing"): a command that lands on or before the ending day (the day after Martinmas) passes at most `WEEK` days
without play, a chapter skip and a wait alike. The winter after Martinmas is one pass, so it is not held to this."""

from gotobeds_app.engine import State, World

from ..violation import PASS_OVER_WEEK, Violation

WEEK = 7
MARTINMAS = "martinmas"


def check_pass(before: State, after: State, world: World) -> list[Violation]:
    passed = after.day - before.day - 1
    martinmas = world.calendar.next_start(0, MARTINMAS)
    if passed <= WEEK or martinmas is None or after.day > martinmas + 1:
        return []
    return [Violation(PASS_OVER_WEEK, f"{passed} days passed from day {before.day + 1}, over {WEEK}")]
