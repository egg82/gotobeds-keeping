"""The night-window readout (`sim/story/nights.py`): night work against open nights over a named window of days, counted
on hand-built states whose answer is known: more work than nights, fewer, a sealed night counted out, and a night the run
never reached left unknown. Printed as one `sim.night_window` line per window, never a failure."""
import logging
from dataclasses import replace
from pathlib import Path

import pytest

from gotobeds_app import engine
from gotobeds_app.engine import Hung, Open, Reached, Slot, State, Thread
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.report import print_nights
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.story.nights import WINDOWS, Nights, Window, load_windows

WORLD = shipped().world()
NIGHT_40 = State(seed=1, day=40, slot=Slot.NIGHT, hours_left=6, turn=0)
KEEPING = "kit"


def _owed(visit: str, due: int) -> Open:
    return Open(visit, due, works=KEEPING)


def _walk(nights: Nights, *states: State) -> Nights:
    for state in states:
        nights.reach(state, WORLD)
    return nights


def test_two_keepings_and_a_slack_ring_over_two_nights_are_more_work_than_nights() -> None:
    owed = replace(NIGHT_40, ledger=(_owed("a", 41), _owed("b", 41)), wall=(Hung("sedge_ferry", 40),))
    nights = _walk(Nights(windows=(Window("w", 40, 41),)), owed, replace(owed, day=41),
                   replace(owed, day=42, slot=Slot.MORNING, ledger=()))
    count = nights.count(Window("w", 40, 41))
    assert (count.work, count.open, count.jobs, count.due, count.nights) == ((3, 3), (True, True), 3, 2, 2)
    assert count.more_work is True
    assert count.tightest == (0, 40, 41), "the ring can wait past the window, so the two keepings fit its two nights"


def test_three_keepings_due_within_two_nights_are_a_crowd_of_one() -> None:
    owed = replace(NIGHT_40, ledger=(_owed("a", 40), _owed("b", 41), _owed("c", 41)))
    nights = _walk(Nights(windows=(Window("w", 40, 42),)), owed, replace(owed, day=41, ledger=owed.ledger[1:]),
                   replace(owed, day=42, ledger=()))
    assert nights.count(Window("w", 40, 42)).tightest == (1, 40, 41)


def test_work_done_early_still_spans_every_night_it_could_have_been_done() -> None:
    owed = replace(NIGHT_40, ledger=(_owed("a", 42), _owed("b", 42)))
    nights = _walk(Nights(windows=(Window("w", 40, 42),)), owed)
    nights.record(owed, Thread("a", ()))
    nights.record(owed, Thread("b", ()))
    done = replace(owed, ledger=())
    _walk(nights, done, replace(done, day=41), replace(done, day=42))
    assert nights.count(Window("w", 40, 42)).tightest == (-1, 40, 40)


def test_a_keeping_threaded_on_its_second_night_and_a_ring_let_go_are_fewer_than_three_nights() -> None:
    owed = replace(NIGHT_40, ledger=(_owed("a", 42),), wall=(Hung("sedge_ferry", 40),))
    nights = Nights(windows=(Window("w", 40, 42),))
    let_go = replace(owed, wall=())
    _walk(nights, owed, replace(let_go, day=41, slot=Slot.MORNING), replace(let_go, day=41))
    nights.record(replace(owed, day=41), Thread("a", ()))
    worked = replace(let_go, day=41, ledger=())
    _walk(nights, worked, replace(worked, day=42, slot=Slot.MORNING), replace(worked, day=42), replace(worked, day=43, slot=Slot.MORNING))
    count = nights.count(Window("w", 40, 42))
    assert (count.work, count.jobs, count.due, count.nights, count.unreached) == ((2, 1, 0), 2, 1, 3, 0)
    assert count.more_work is False


def test_a_sealed_night_is_not_an_open_night_and_as_much_work_as_nights_is_not_more() -> None:
    sealed = State(seed=1, day=35, slot=Slot.NIGHT, hours_left=0, turn=0, workings=tuple((d, "keeping") for d in (2, 8, 15, 22)),
                   ledger=(_owed("a", 37),))
    assert 35 in engine.sealed_nights(sealed, WORLD) and 37 not in engine.sealed_nights(sealed, WORLD)
    nights = _walk(Nights(windows=(Window("w", 35, 37),)), sealed, replace(sealed, day=36),
                   replace(sealed, day=37, hours_left=6), replace(sealed, day=38, slot=Slot.MORNING, ledger=()))
    count = nights.count(Window("w", 35, 37))
    assert (count.work, count.open, count.jobs, count.nights) == ((1, 1, 1), (False, False, True), 1, 1)
    assert count.more_work is False
    assert count.tightest == (0, 35, 35), "a tie goes to the shortest run, the earliest first"


def test_a_night_never_reached_is_unknown_not_empty(caplog: pytest.LogCaptureFixture) -> None:
    nights = _walk(Nights(windows=(Window("w", 40, 42),)), replace(NIGHT_40, ledger=(_owed("a", 42),)))
    count = nights.count(Window("w", 40, 42))
    assert (count.work, count.open, count.unreached, count.more_work) == ((1, None, None), (True, None, None), 2, None)
    run = Run(1, "p", 41, NIGHT_40, (), (), Readout(nights=nights), 0)
    with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
        print_nights(run)
    fields = [getattr(r, "fields") for r in caplog.records if r.getMessage() == "sim.night_window"]
    assert fields == [{"seed": 1, "player": "p", "window": "w", "days": "40-42", "work": "1,-,-", "open": "1,-,-",
                       "jobs": 1, "due_inside": 1, "nights": 1, "unreached": 2, "more_work_than_nights": "-",
                       "tightest": "-", "tightest_days": "-"}]


def test_once_an_ending_is_fixed_no_night_work_is_open() -> None:
    owed = replace(NIGHT_40, ledger=(_owed("a", 41),), wall=(Hung("sedge_ferry", 40),))
    ended = replace(owed, day=41, ending=Reached("the_shop", "shop", "few"))
    count = _walk(Nights(windows=(Window("w", 40, 41),)), owed, ended).count(Window("w", 40, 41))
    assert (count.work, count.jobs) == ((2, 0), 2)


def test_the_windows_on_file_load_and_a_window_ending_before_it_starts_is_refused(tmp_path: Path) -> None:
    assert Window("wat_second_week", 40, 46) in WINDOWS
    bad = tmp_path / "windows.json"
    bad.write_text('{"windows": [{"id": "backwards", "first": 46, "last": 40}]}')
    with pytest.raises(ValueError, match="backwards"):
        load_windows(bad)
