"""The days-passed fragments' content check (`content/days_passed/checks.py`) on the shipped content, and with each
fault planted."""
from dataclasses import replace

from gotobeds_app.content.days_passed.checks import check_days_passed
from gotobeds_app.engine.content.kinds.days_passed import DaysPassed
from gotobeds_app.services import shipped

LIB = shipped()


def _passed() -> DaysPassed:
    passed = LIB.content.days_passed
    assert passed is not None
    return passed


PASSED = _passed()


def problems(**changes: object) -> list[tuple[str, str]]:
    content = replace(LIB.content, days_passed=replace(PASSED, **changes))
    return [(p.where, p.reason) for p in check_days_passed(content, LIB.calendar)]


def test_the_shipped_fragments_are_sound() -> None:
    assert list(check_days_passed(LIB.content, LIB.calendar)) == []


def test_each_fault_is_found() -> None:
    counts = dict(PASSED.counts)
    assert problems(counts={**counts, "day": "no_such_line"}) == [("days_passed.counts.day", "unknown_id")]
    assert problems(counts={**counts, "days": "walk_hand"}) == []  # a shop line of another scene is still a shop line
    assert problems(counts={**counts, "days": "josiah_salt_in"}) == [("days_passed.counts.days", "not_shop")]
    assert problems(counts={k: v for k, v in counts.items() if k != "month"}) == [("days_passed.counts", "wrong_cases")]
    assert problems(feasts={k: v for k, v in PASSED.feasts.items() if k != "one"}) == [("days_passed.feasts", "wrong_cases")]
    assert problems(when={k: v for k, v in PASSED.when.items() if k != "night"}) == [("days_passed.when", "wrong_cases")]
    assert problems(when={**PASSED.when, "morning": "no_such_line"}) == [("days_passed.when.morning", "unknown_id")]
    carter = replace(PASSED.events[0], event="no_such_event", met="nobody")
    assert problems(events=(carter, *PASSED.events[1:])) == [("days_passed.events[0].event", "unknown_id"),
                                                             ("days_passed.events[0].met", "unknown_id"),
                                                             ("days_passed.events[2].outranks", "unknown_id")]
    chalk = replace(PASSED.events[1], lines=dict(PASSED.events[0].lines))
    assert problems(events=(PASSED.events[0], chalk, *PASSED.events[2:])) == [("days_passed.events[1].lines", "wrong_cases")]
    stray = replace(PASSED.events[0], long=("still",))  # the carter has no chalk case
    assert problems(events=(stray, *PASSED.events[1:])) == [("days_passed.events[0].long", "wrong_cases")]


def test_a_story_event_must_name_a_beat_a_line_and_a_feast_day() -> None:
    wedding = PASSED.story_events[0]
    assert problems(story_events=(replace(wedding, beat="no_such_beat"),)) == [("days_passed.story_events[0].beat", "unknown_id")]
    assert problems(story_events=(replace(wedding, line="no_such_line"),)) == [("days_passed.story_events[0].line", "unknown_id")]
    assert problems(story_events=(replace(wedding, line="josiah_salt_in"),)) == [("days_passed.story_events[0].line", "not_shop")]
    assert problems(story_events=(replace(wedding, day=53),)) == [("days_passed.story_events[0].day", "no_feast")]
