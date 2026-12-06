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
    assert problems(one="no_such_line") == [("days_passed.one", "unknown_id")]
    assert problems(many="walk_hand") == []  # a shop line of another scene is still a shop line
    assert problems(many="josiah_salt_in") == [("days_passed.many", "not_shop")]
    assert problems(feasts={k: v for k, v in PASSED.feasts.items() if k != "only"}) == [("days_passed.feasts", "wrong_cases")]
    carter = replace(PASSED.events[0], event="no_such_event", met="nobody")
    assert problems(events=(carter, *PASSED.events[1:])) == [("days_passed.events[0].event", "unknown_id"),
                                                             ("days_passed.events[0].met", "unknown_id")]
    chalk = replace(PASSED.events[1], lines=dict(PASSED.events[0].lines))
    assert problems(events=(PASSED.events[0], chalk, *PASSED.events[2:])) == [("days_passed.events[1].lines", "wrong_cases")]
