"""The closing vignettes' content checks (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette,
and the odd one is off"), as `content/__init__.py` lists them under Idle."""

from collections.abc import Iterator

from ...engine import Calendar, Content, Idle
from ..problem import Problem

HELD_UNPLAYED = ("green_swithin",)
"""Vignettes whose window holds no played day of their season, held until their day is moved (#966): St Swithin's day, 164, is skipped."""


def check_idle(content: Content, calendar: Calendar) -> Iterator[Problem]:
    idle = content.idle
    if idle is None:
        return
    lines, seasons = {x.id for x in content.lines}, {s.id for s in calendar.seasons}
    for i, v in enumerate(idle.vignettes):
        if v.line not in lines:
            yield Problem(f"idle.vignettes[{i}].line", "unknown_id")
        if v.season is not None and v.season not in seasons:
            yield Problem(f"idle.vignettes[{i}].season", "unknown_id")
    for kind, vignettes in (("warm", idle.warm), ("once", idle.once)):
        yield from (Problem(f"idle.{kind}[{i}].line", "unknown_id") for i, v in enumerate(vignettes) if v.line not in lines)
    for season in sorted(seasons) if seasons else [None]:
        yield from (Problem(f"idle.{'off' if off else 'plain'}.{season}", "empty_pool") for off in (False, True)
                    if not idle.pool(off, season))
    yield from _idle_windows(idle, calendar)
    played = {d.day for d in content.days.played}
    for i, v in enumerate(idle.vignettes):
        if v.id not in HELD_UNPLAYED and (v.from_day is not None or v.to_day is not None) and not any(
                (v.from_day or 1) <= d <= (v.to_day or d) and v.season in (None, calendar.facts(d).season) for d in played):
            yield Problem(f"idle.vignettes[{i}].window", "no_played_day")


def _idle_windows(idle: Idle, calendar: Calendar) -> Iterator[Problem]:
    """`empty_pool` at `idle.plain.<season>.day<d>` for the first day of each run of days, over a year from day 1, whose
    windows leave the season's plain pool empty, when the season has plain vignettes at all."""
    before: tuple[str | None, bool] = (None, False)
    for day in range(1, 366):
        season = calendar.facts(day).season
        now = (season, bool(idle.pool(False, season)) and not idle.pool(False, season, day))
        if now[1] and now != before:
            yield Problem(f"idle.plain.{season}.day{day}", "empty_pool")
        before = now
