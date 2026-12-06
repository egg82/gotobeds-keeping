"""Every played day from the first week to Martinmas shows a rumour in its rumoured days (the four after the certain
days), so a player never reads a bare week: a rumour reaches a player only from a played day, since a player stands on
no other (`docs/decisions/counter.md`, "The front room's ordinary customers")."""
from gotobeds_app.engine import CERTAIN_DAYS, WEEK_DAYS
from gotobeds_app.services import shipped

FIRST = 10
"""The first played day after the premise week, whose rumours are the four of days 4 to 9."""
MARTINMAS = 283
"""The day before the ending is decided (`docs/story/village/almanac.md`, "The months", November)."""


def bare(played: list[int], rumours: list[int]) -> list[int]:
    """The played days whose rumoured days (`CERTAIN_DAYS + 1` to `WEEK_DAYS - 1` after them) hold no rumour."""
    return [d for d in played if not any(d + CERTAIN_DAYS + 1 <= r < d + WEEK_DAYS for r in rumours)]


def test_a_bare_week_is_found() -> None:
    assert bare([10, 20], [16]) == [20], "a rumour on day 16 reaches day 10 and not day 20"
    assert bare([10], [12, 17]) == [10], "a rumour inside the certain days, or past the week, is not read"
    assert bare([10], [13, 16]) == []


def test_every_played_day_to_martinmas_reads_a_rumour() -> None:
    lib = shipped()
    played = [p.day for p in lib.content.days.played if FIRST <= p.day <= MARTINMAS]
    assert len(played) > 20, "the played days are what the check walks"
    assert bare(played, [r.day for r in lib.content.rumours]) == []
