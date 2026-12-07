"""No played day marked quiet falls on a Thursday: the shipped content holds it, and a quiet flag moved onto a Thursday
goes red."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.services import shipped

LIB = shipped()
PLAYED = LIB.content.days.played
QUIET = next(d for d in PLAYED if d.quiet)


def reasons(day: int) -> list[str]:
    """The quiet flag moved off day 36 onto `day`; every reason the checks give for `quiet_on_thursday`."""
    moved = tuple(replace(d, quiet=d.day == day) for d in PLAYED)
    content = replace(LIB.content, days=replace(LIB.content.days, played=moved))
    return [p.reason for p in check_content(content, LIB.calendar, LIB.cases) if p.reason == "quiet_on_thursday"]


def weekday(day: int) -> str:
    return LIB.calendar.facts(day).weekday


def test_the_shipped_content_has_no_quiet_thursday() -> None:
    assert QUIET.day == 36
    assert not any(p.reason == "quiet_on_thursday" for p in check_content(LIB.content, LIB.calendar, LIB.cases))


def test_a_quiet_flag_moved_onto_a_thursday_is_refused() -> None:
    thursday = next(d.day for d in PLAYED if weekday(d.day) == "thursday")
    assert reasons(thursday) == ["quiet_on_thursday"]


def test_a_quiet_flag_moved_onto_another_weekday_is_clear() -> None:
    other = next(d.day for d in PLAYED if weekday(d.day) == "friday")
    assert reasons(other) == []
