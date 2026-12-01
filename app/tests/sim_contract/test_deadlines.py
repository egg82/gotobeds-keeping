"""No deadline falls where the player cannot act: the simulator's check and the content loader's both go red on a planted
violation, and stay quiet on the shipped content and on the unplanted control."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.deadline_checks import check_deadlines
from gotobeds_app.content.load import DATA
from gotobeds_app.engine import Hung, Open, SLACK_DAYS, Slot, new_game
from gotobeds_app.sim.deadlines import check_deadlines as check_state
from tests.sim_contract.lib import library

WORLD = library().world()
NINE_NIGHTS = next(d for d in range(1, 400) if WORLD.calendar.is_closed(d, Slot.NIGHT))
RING_VISIT = "wat_kit_renewal"


def _placed(visit: str) -> int:
    return next(d.day for d in WORLD.content.days.played for beats in d.beats.values() if visit in beats)


def test_the_shipped_content_has_no_deadline_in_a_closed_slot():
    assert NINE_NIGHTS > 1  # the control below needs the calendar to close a night
    assert check_deadlines(library().content, library().calendar) == ()


def test_a_commission_due_in_the_closed_nights_goes_red_in_the_run_and_in_the_loader():
    ok = replace(new_game(1, WORLD), ledger=(Open(RING_VISIT, NINE_NIGHTS - 1),))
    bad = replace(ok, ledger=(Open(RING_VISIT, NINE_NIGHTS),))
    assert check_state(ok, WORLD) == []
    assert [v.invariant for v in check_state(bad, WORLD)] == ["deadline_closed"]
    content = library().content
    visits = tuple(replace(v, due_in_days=NINE_NIGHTS - _placed(RING_VISIT)) if v.id == RING_VISIT else v for v in content.visits)
    [problem] = check_deadlines(replace(content, visits=visits), library().calendar)
    assert problem.reason == "visit_due_closed" and problem.where == f"visits[{[v.id for v in content.visits].index(RING_VISIT)}].due_in_days"


def test_a_commission_that_owes_no_ring_may_fall_due_in_the_closed_nights():
    plain = next(v.id for v in WORLD.content.visits if v.due_in_days and not any(r.works for r in v.on_outcome.values()))
    assert check_state(replace(new_game(1, WORLD), ledger=(Open(plain, NINE_NIGHTS),)), WORLD) == []


def test_a_ring_whose_last_slack_day_is_a_closed_night_goes_red_in_the_run_and_in_the_loader():
    ring = WORLD.content.rings[0]
    ok = replace(new_game(1, WORLD), wall=(Hung(ring.id, NINE_NIGHTS - SLACK_DAYS, ring.holders),))
    bad = replace(ok, wall=(Hung(ring.id, NINE_NIGHTS - SLACK_DAYS + 1, ring.holders),))
    assert check_state(ok, WORLD) == []
    assert [v.invariant for v in check_state(bad, WORLD)] == ["deadline_closed"]
    on = WORLD.calendar.date_of(NINE_NIGHTS)
    content = library().content
    rings = (replace(content.rings[0], due=(on.month, on.day)), *content.rings[1:])
    problems = check_deadlines(replace(content, rings=rings), library().calendar)
    assert [(p.where, p.reason) for p in problems][:1] == [("rings[0].due", "ring_last_day_closed")]


def test_the_loader_refuses_a_ring_dated_into_the_closed_nights_with_its_where_path(tmp_path: Path):
    shutil.copytree(DATA, tmp_path / "data")
    rings = json.loads((tmp_path / "data" / "rings.json").read_text(encoding="utf-8"))
    on = WORLD.calendar.date_of(NINE_NIGHTS)
    rings[0]["due"] = f"{on.month:02d}-{on.day:02d}"
    (tmp_path / "data" / "rings.json").write_text(json.dumps(rings), encoding="utf-8")
    with pytest.raises(ContentCheckError) as refused:
        load_content(tmp_path / "data")
    assert [(p.where, p.reason) for p in refused.value.problems] == [("rings[0].due", "ring_last_day_closed")]
