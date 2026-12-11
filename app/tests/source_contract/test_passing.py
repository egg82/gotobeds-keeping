"""Sourcing and empty slots: while work is open, a sourcing the engine accepts keeps an afternoon from passing on a played
day, or when it comes with a calendar event; the herb bed alone never stops a day the story does not fill unless what
it brings would let something owed be made (`test_promise.py`), and with nothing open nothing stops."""
import pytest

from gotobeds_app.engine import EndSlot, Slot, apply

from tests.source_contract import build as sb
from tests.visits_contract import build as vb


def test_a_played_days_afternoon_with_the_herb_bed_is_offered() -> None:
    w = sb.world()
    morning = sb.owe(w)
    assert (morning.day, morning.slot) == (1, Slot.MORNING)
    after = apply(morning, EndSlot(), w)
    assert (after.day, after.slot) == (1, Slot.AFTERNOON)


def test_without_sourcing_the_same_afternoon_passes() -> None:
    w = sb.world(sourcing=[])
    after = apply(sb.owe(w), EndSlot(), w)
    assert (after.day, after.slot) == (2, Slot.MORNING)


def test_the_cart_stops_its_afternoon_on_a_day_the_story_does_not_fill() -> None:
    w = sb.world()
    day2 = apply(apply(sb.owe(w), EndSlot(), w), EndSlot(), w)  # day 1 afternoon, then its empty night passes
    assert (day2.day, day2.slot) == (2, Slot.MORNING) and day2.ledger
    after = apply(day2, EndSlot(), w)
    assert (after.day, after.slot) == (2, Slot.AFTERNOON)


def test_the_cart_does_not_stop_it_when_it_cannot_be_paid() -> None:
    w = sb.world({"bottle": 0, "tea": 0})
    day2 = apply(apply(sb.owe(w), EndSlot(), w), EndSlot(), w)
    after = apply(day2, EndSlot(), w)
    assert (after.day, after.slot) == (3, Slot.MORNING)


@pytest.mark.xfail(strict=True, reason="#828: the cart holds its afternoon only while work is open")
def test_the_cart_holds_a_played_carter_afternoon_with_nothing_open() -> None:
    w = sb.world(played=((1, vb.day_of()), (2, vb.day_of()), (8, vb.day_of(["d_owe"]))))
    landed = apply(vb.place(w, 1, "morning"), EndSlot(), w)
    assert not landed.ledger and (landed.day, landed.slot) == (2, Slot.AFTERNOON)


def test_the_herb_bed_alone_never_stops_an_unplayed_afternoon() -> None:
    w = sb.world()
    day2 = apply(apply(sb.owe(w), EndSlot(), w), EndSlot(), w)
    day3 = apply(apply(day2, EndSlot(), w), EndSlot(), w)  # day 2 afternoon (cart), then its night passes
    assert (day3.day, day3.slot) == (3, Slot.MORNING) and day3.ledger
    after = apply(day3, EndSlot(), w)
    assert (after.day, after.slot) == (4, Slot.MORNING)


def test_with_nothing_open_a_played_afternoon_passes_to_the_skip() -> None:
    w = sb.world()
    after = apply(vb.start(w), EndSlot(), w)  # d_owe goes onto the ledger undiagnosed: the afternoon is offered for it
    assert (after.day, after.slot) == (1, Slot.AFTERNOON)
    empty = sb.world(played=((1, vb.day_of()), (8, vb.day_of(["d_owe"]))))
    landed = apply(vb.place(empty, 1, "morning"), EndSlot(), empty)
    assert (landed.day, landed.slot) == (8, Slot.MORNING)
