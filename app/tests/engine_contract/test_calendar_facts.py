"""A closure keyed to an ending. The rest of what a day is: `tests/calendar_contract/`."""
from gotobeds_app.engine import Slot
from tests.engine_contract.calfix import calendar


def test_a_closure_keyed_to_an_ending_holds_only_in_that_ending() -> None:
    keyed = calendar(events=[{"id": "vigil", "name": "Vigil", "closes": ["night"], "closes_in_ending": "vigil_end",
                              "when": {"weekdays": ["monday"]}}])
    assert keyed.facts(1).closed == () and keyed.facts(1, "other").closed == ()
    assert keyed.facts(1, "vigil_end").closed == (Slot.NIGHT,)
    assert keyed.is_closed(1, Slot.NIGHT, "vigil_end") and not keyed.is_closed(1, Slot.NIGHT)


def test_a_closure_keyed_to_an_ending_waits_for_the_feast_it_plays_at() -> None:
    keyed = calendar(events=[{"id": "vigil", "name": "Vigil", "closes": ["night"], "closes_in_ending": "vigil_end",
                              "closes_after": "plough_monday", "when": {"weekdays": ["monday"]}}])
    first = keyed.next_start(0, "plough_monday")
    mondays = [d for d in range(1, 400) if keyed.facts(d).weekday == "monday"]
    closed = [d for d in mondays if keyed.is_closed(d, Slot.NIGHT, "vigil_end")]
    assert first is not None and closed == [d for d in mondays if d > first] and len(closed) < len(mondays)
