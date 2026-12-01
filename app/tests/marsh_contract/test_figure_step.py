"""The back-step line stops only the day Ebba arrives (`marsh/figure.py`): after that it rides along on played days and
never stops a chapter skip or a wait, which list her among what passes. Days 5 and 20 are played; she arrives on day 6."""
import pytest

from gotobeds_app.engine import (EndSlot, Refused, Slot, WaitFor, apply, counter, preview_end_slot, preview_wait, waitable)
from gotobeds_app.engine.marsh.figure import arrival_day
from tests.marsh_contract.test_figure import FIGURE, played_day, nights, on, world

ARRIVES = nights(1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4, 5, kind="forgetting")
"""Fourteen forgettings (they cost no years), the last on the night of day 5: at two to a post she reaches the back step on day 6."""
LATER = (played_day(5, "placed"), played_day(13, "placed"), played_day(20, "placed"))


def test_she_arrives_the_day_after_the_working_that_brings_her() -> None:
    assert arrival_day(on(5)) is None
    assert arrival_day(on(5, *ARRIVES[:-1])) is None
    assert arrival_day(on(7, *ARRIVES)) == 6


def test_a_skip_stops_the_day_she_arrives_and_passes_the_mornings_after() -> None:
    w = world(FIGURE, LATER)
    tonight = on(5, *ARRIVES, slot=Slot.NIGHT)
    stop = preview_end_slot(tonight, w)
    assert (stop.skipped, stop.arrives.day, stop.passing) == ((), 6, ()), "the arrival is a beat: no skip over it"
    arrived = apply(tonight, EndSlot(), w)
    assert (arrived.day, counter(arrived, w)) == (6, "at_step")
    later = on(6, *ARRIVES, slot=Slot.NIGHT)
    skip = preview_end_slot(later, w)
    assert ([d.day for d in skip.skipped], skip.arrives.day, skip.passing) == ([7, 8, 9, 10, 11, 12], 13, ("passing",))
    assert apply(later, EndSlot(), w).day == 13


def test_a_wait_never_stops_on_her_and_lists_her_among_what_passes() -> None:
    w = world(FIGURE, LATER)
    state = on(6, *ARRIVES, slot=Slot.AFTERNOON)
    wait = preview_wait(state, w, "chalk")
    assert (wait.arrives.day, [d.day for d in wait.days], wait.passing) == (13, [6, 7, 8, 9, 10, 11, 12], ("passing",))
    assert apply(state, WaitFor("chalk"), w).day == 13
    assert dict((x.id, x.preview.passing) for x in waitable(state, w) if x.preview)["chalk"] == ("passing",)


def test_a_wait_across_the_day_she_arrives_is_refused_like_one_across_a_played_day() -> None:
    w = world(FIGURE, LATER)
    with pytest.raises(Refused) as refused:
        preview_wait(on(5, *ARRIVES, slot=Slot.NIGHT), w, "fair")
    assert refused.value.reason == "played_day_between"


def test_a_refused_wait_says_nothing_of_her() -> None:
    w = world(FIGURE, LATER)
    state = on(5, *ARRIVES, slot=Slot.NIGHT)
    with pytest.raises(Refused) as refused:
        preview_wait(state, w, "fair")
    assert (refused.value.reason, str(refused.value), refused.value.args) == ("played_day_between",) * 2 + (("played_day_between",),)
    listed = {x.id: x.refused for x in waitable(state, w)}
    assert listed["fair"] == "played_day_between", "a played day's own code, nothing of hers"


def test_nothing_is_listed_before_she_stands_at_the_back_step_or_without_her_content() -> None:
    w = world(FIGURE, LATER)
    assert preview_wait(on(6, *ARRIVES[:-2], slot=Slot.AFTERNOON), w, "chalk").passing == ()
    bare = world(None, LATER)
    assert preview_wait(on(6, *ARRIVES, slot=Slot.AFTERNOON), bare, "chalk").passing == ()
