"""Paying years shows on the body (docs/decisions/workings.md, "Paying years shows on the body"): the shop says the line
of a band when a payment of years takes the shopkeeper into it, the higher one when it took two, once a save."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.content.years_marks.checks import check_years_marks
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
TEXT = {x.id: x.text for x in LIB.content.lines if x.text}
MARKS = dict(LIB.content.years_marks or {})


def paid(k: int) -> engine.State:
    """A save at night that has paid for `k` keepings: 3, 7, 12, 18, 25... years spent."""
    return replace(engine.State(seed=5, day=40, slot=engine.Slot.NIGHT, hours_left=4, turn=1),
                   workings=tuple((d, "keeping") for d in range(k)))


def said(before: int, after: int) -> list[str]:
    lines, _ = said_lines(paid(before), paid(after), engine.Wait(1), WORLD)
    return ["".join(s.text for s in line.spans) for line in lines]


def test_each_band_has_the_line_the_design_session_passed() -> None:
    assert [(b, TEXT[MARKS[b]]) for b in ("first", "second", "third", "plain")] == [
        ("first", "You tie off the last knot. Your hands ache to the wrist, the way Ebba's did on cold mornings."),
        ("second", "You kneel to bank the stove, and getting up again takes both hands."),
        ("third", "On your way back through the shop, someone older is carrying your candle in the dark window."),
        ("plain", "Halfway up the stairs to bed you stop, and stand there until your breath comes back.")]
    assert list(check_years_marks(LIB.content)) == []


def test_crossing_a_band_plays_its_line() -> None:
    assert [engine.years_band(paid(k), WORLD) for k in range(1, 5)] == ["first", "second", "third", "plain"]
    assert [said(k, k + 1) for k in range(4)] == [[TEXT[MARKS[b]]] for b in ("first", "second", "third", "plain")]


def test_a_payment_crossing_no_band_plays_nothing() -> None:
    assert said(4, 5) == [] and said(5, 6) == [] and said(0, 0) == []


def test_a_payment_crossing_two_bands_plays_only_the_higher() -> None:
    assert said(0, 2) == [TEXT[MARKS["second"]]]
    assert said(1, 4) == [TEXT[MARKS["plain"]]]


def test_walking_the_whole_save_plays_each_line_once() -> None:
    played = [line for k in range(9) for line in said(k, k + 1)]
    assert played == [TEXT[MARKS[b]] for b in ("first", "second", "third", "plain")]
