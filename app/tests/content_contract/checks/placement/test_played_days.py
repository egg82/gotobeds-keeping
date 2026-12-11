"""Every day a `played` calendar event holds before the ending day is a played day, and no echo pair rides a heavy beat's
day: the shipped content holds both, and each goes red when planted."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.engine.content import PlayedDay
from gotobeds_app.services import shipped

LIB = shipped()
PLAYED = LIB.content.days.played


def reasons(played: tuple[PlayedDay, ...], reason: str) -> list[tuple[str, tuple[str, ...]]]:
    content = replace(LIB.content, days=replace(LIB.content.days, played=played))
    return [(p.where, p.detail) for p in check_content(content, LIB.calendar, LIB.cases) if p.reason == reason]


def test_the_shipped_content_plays_every_carter_day_and_keeps_echoes_off_heavy_days() -> None:
    found = {p.reason for p in check_content(LIB.content, LIB.calendar, LIB.cases)}
    assert not found & {"event_day_unplayed", "echo_on_heavy_day"}


def test_a_plain_anchor_day_taken_out_is_refused_with_its_day() -> None:
    plain = next(d for d in PLAYED if d.day > 2 and not any(d.beats.values()))
    carter = next(i for i, e in enumerate(LIB.calendar.events) if e.played)
    assert reasons(tuple(d for d in PLAYED if d is not plain), "event_day_unplayed") == [
        (f"calendar.events[{carter}]", (str(plain.day),))]


def test_an_echo_pair_moved_onto_a_heavy_beats_day_is_refused() -> None:
    heavy = LIB.content.heavy_beats
    i = next(i for i, d in enumerate(PLAYED) if heavy & {b for beats in d.beats.values() for b in beats})
    planted = tuple(replace(d, echo_pair=True) if n == i else d for n, d in enumerate(PLAYED))
    assert reasons(planted, "echo_on_heavy_day") == [(f"days.played[{i}].echo_pair", ())]
