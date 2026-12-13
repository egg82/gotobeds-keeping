"""The winter passages' content check (`content/days_passed/passage_checks.py`) on the shipped content, and with each
fault planted: every ending that jumps has a herald on the ending day and a passage landing where its jump lands, and
every feast a passage leaves out of the composed line has a line telling it."""
from dataclasses import replace

from gotobeds_app.content.days_passed.passage_checks import check_passages, landings
from gotobeds_app.engine.content.kinds.days_passed import DaysPassed
from gotobeds_app.engine.content.kinds.passages import Passage, PassageLine
from gotobeds_app.services import shipped

LIB = shipped()


def _passed() -> DaysPassed:
    passed = LIB.content.days_passed
    assert passed is not None
    return passed


PASSED = _passed()
BROKER = next(i for i, p in enumerate(PASSED.passages) if p.ending == "the_broker")


def problems(*passages: Passage) -> list[tuple[str, str]]:
    content = replace(LIB.content, days_passed=replace(PASSED, passages=passages))
    return [(p.where, p.reason) for p in check_passages(content, LIB.calendar)]


def with_broker(**changes: object) -> list[tuple[str, str]]:
    planted = list(PASSED.passages)
    planted[BROKER] = replace(planted[BROKER], **changes)
    return problems(*planted)


def test_the_shipped_passages_are_sound_and_cover_every_ending_that_jumps() -> None:
    assert list(check_passages(LIB.content, LIB.calendar)) == []
    jumps = landings(LIB.content)
    assert set(jumps) == {"nine_nights", "honest_prices", "sent_home", "the_broker", "led_home", "boots_that_fit",
                          "spread_thin", "everyone_else"}
    assert {p.ending: p.day for p in PASSED.passages} == jumps


def test_an_ending_that_jumps_with_no_passage_is_found() -> None:
    endings = LIB.content.endings
    assert endings is not None
    at = next(i for i, e in enumerate(endings.endings) if e.id == "the_broker")
    rest = [p for p in PASSED.passages if p.ending != "the_broker"]
    assert problems(*rest) == [(f"endings.endings[{at}]", "missing_passage")]


def test_each_fault_is_found() -> None:
    where = f"days_passed.passages[{BROKER}]"
    assert with_broker(ending="no_such_ending") == [(f"{where}.ending", "unknown_id"), (f"{where}.herald", "herald_unkeyed"),
                                                    *problems_missing("the_broker")]
    assert with_broker(ending="the_shop", herald="shop_last_morning") == [(where, "no_jump"), *problems_missing("the_broker")]
    assert with_broker(day=365) == [(f"{where}.day", "wrong_landing")]
    assert with_broker(herald="no_such_scene") == [(f"{where}.herald", "unknown_id")]
    assert with_broker(herald="broker_candlemas") == [(f"{where}.herald", "herald_unplaced")]
    assert with_broker(herald="spread_herald") == [(f"{where}.herald", "herald_unkeyed")]
    told = PASSED.passages[BROKER].lines
    assert with_broker(lines=told[:1] + told[2:]) == [(f"{where}.feasts[0]", "feast_untold")]
    assert with_broker(feasts=("plough_monday", "michaelmas_eve")) == [(f"{where}.feasts[1]", "unknown_id"),
                                                                       (f"{where}.lines[1].feast", "bad_value")]
    assert with_broker(lines=(*told, PassageLine("winter_broker_1", "no_such_feast"))) == [(f"{where}.lines[5].feast", "unknown_id")]


def problems_missing(ending: str) -> list[tuple[str, str]]:
    endings = LIB.content.endings
    assert endings is not None
    return [(f"endings.endings[{i}]", "missing_passage") for i, e in enumerate(endings.endings) if e.id == ending]
