"""A deadline leaves the player a slot to act in: the simulator's check and the content loader's both go red when every
slot the action needs is closed in the window, and stay quiet when an earlier night is open or the shipped content is
played."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.deadline_checks import check_deadlines
from gotobeds_app.content.load import DATA
from gotobeds_app.engine import Content, Hung, Open, SLACK_DAYS, Slot, new_game
from gotobeds_app.sim.deadlines import check_deadlines as check_state
from tests.sim_contract.lib import library

WORLD = library().world()
ENDING = "nine_nights"
CLOSED = next(d for d in range(1, 800) if WORLD.calendar.is_closed(d, Slot.NIGHT, ENDING))
"""The first night the Nine nights ending closes; the closing runs on from it. It is in the year after the first Martinmas:
the same nights in year one are open ones."""
RING_VISIT = "wat_kit_renewal"
RING = WORLD.content.rings[0]
BEFORE = new_game(1, WORLD)


def _taken(day: int, due: int):
    """The state a commission owing a ring is first on the ledger in, taken on the morning of `day`."""
    return check_state(BEFORE, replace(BEFORE, day=day, slot=Slot.MORNING, ledger=(Open(RING_VISIT, due),)), WORLD)


def _hung(due: int):
    return check_state(BEFORE, replace(BEFORE, wall=(Hung(RING.id, due, RING.holders),)), WORLD)


def _moved(content: Content, day: int, due_in_days: int) -> Content:
    played = tuple(replace(d, day=day) if any(RING_VISIT in b for b in d.beats.values()) else d for d in content.days.played)
    visits = tuple(replace(v, due_in_days=due_in_days) if v.id == RING_VISIT else v for v in content.visits)
    return replace(content, days=replace(content.days, played=played), visits=visits)


def _ring_dated(content: Content, day: int) -> Content:
    on = WORLD.calendar.date_of(day)
    return replace(content, rings=(replace(RING, due=(on.month, on.day)), *content.rings[1:]))


def test_the_shipped_content_leaves_a_slot_to_act_in():
    assert CLOSED > 1 and not WORLD.calendar.is_closed(CLOSED - 1, Slot.NIGHT, ENDING)
    assert not WORLD.calendar.is_closed(CLOSED, Slot.NIGHT) and WORLD.calendar.endings == (None, ENDING)
    assert check_deadlines(library().content, library().calendar) == ()


def test_a_commission_with_every_night_closed_goes_red_and_an_earlier_open_night_keeps_it_quiet():
    assert [v.invariant for v in _taken(CLOSED + 1, CLOSED + 3)] == ["deadline_closed"]
    assert _taken(CLOSED - 2, CLOSED + 3) == []  # the due night is closed, the night of day CLOSED - 2 is not
    content, calendar = library().content, library().calendar
    [problem] = check_deadlines(_moved(content, CLOSED + 1, 3), calendar)
    assert (problem.reason, problem.where) == ("visit_due_closed", f"visits[{[v.id for v in content.visits].index(RING_VISIT)}].due_in_days")
    assert check_deadlines(_moved(content, CLOSED - 2, 5), calendar) == ()


def test_a_deadline_inside_the_ending_years_closed_nights_goes_red_though_year_one_leaves_them_open():
    ordinary = replace(library().calendar, events=tuple(replace(e, closes_in_ending=None, closes=frozenset()) for e in library().calendar.events))
    assert ordinary.endings == (None,) and not ordinary.is_closed(CLOSED, Slot.NIGHT)
    content = _ring_dated(library().content, CLOSED)
    assert check_deadlines(content, ordinary) == ()   # the control: with no closure at all, the same night is open
    assert [p.reason for p in check_deadlines(content, library().calendar)] == ["ring_no_open_night"]


def test_a_deadline_inside_the_nine_nights_is_quiet_in_year_one_and_red_in_the_ending_year():
    content, calendar = library().content, library().calendar
    year_one = CLOSED - 365
    assert not calendar.is_closed(year_one, Slot.NIGHT, ENDING) and calendar.date_of(year_one).month == 3
    assert check_deadlines(_moved(content, year_one + 1, 3), calendar) == ()
    assert [p.reason for p in check_deadlines(_moved(content, CLOSED + 1, 3), calendar)] == ["visit_due_closed"]


def test_a_commission_owing_no_ring_needs_any_open_slot_and_a_commission_already_on_the_ledger_is_not_rechecked():
    plain = next(v.id for v in WORLD.content.visits if v.due_in_days and not any(r.works for r in v.on_outcome.values()))
    taken = replace(BEFORE, day=CLOSED + 1, slot=Slot.NIGHT, ledger=(Open(plain, CLOSED + 3),))
    assert check_state(BEFORE, taken, WORLD) == []
    held = replace(BEFORE, ledger=(Open(RING_VISIT, CLOSED + 3),))
    assert check_state(held, replace(held, day=CLOSED + 1, slot=Slot.MORNING), WORLD) == []


def test_a_ring_with_every_slack_night_closed_goes_red_and_an_earlier_open_night_keeps_it_quiet():
    assert [v.invariant for v in _hung(CLOSED)] == ["deadline_closed"]
    assert _hung(CLOSED - SLACK_DAYS + 1) == _hung(CLOSED - 1) == []  # the slack window's last night is closed, an earlier one is open
    content, calendar = library().content, library().calendar
    assert [(p.where, p.reason) for p in check_deadlines(_ring_dated(content, CLOSED), calendar)] == [("rings[0].due", "ring_no_open_night")]
    assert check_deadlines(_ring_dated(content, CLOSED - SLACK_DAYS + 1), calendar) == ()


def test_a_ring_already_on_the_wall_is_not_rechecked():
    hung = replace(BEFORE, wall=(Hung(RING.id, CLOSED, RING.holders),))
    assert check_state(hung, replace(hung, day=CLOSED), WORLD) == []


def test_the_loader_refuses_a_ring_dated_into_the_closed_nights_with_its_where_path(tmp_path: Path):
    shutil.copytree(DATA, tmp_path / "data")
    rings = json.loads((tmp_path / "data" / "rings.json").read_text(encoding="utf-8"))
    on = WORLD.calendar.date_of(CLOSED)
    rings[0]["due"] = f"{on.month:02d}-{on.day:02d}"
    (tmp_path / "data" / "rings.json").write_text(json.dumps(rings), encoding="utf-8")
    with pytest.raises(ContentCheckError) as refused:
        load_content(tmp_path / "data")
    assert [(p.where, p.reason) for p in refused.value.problems] == [("rings[0].due", "ring_no_open_night")]
