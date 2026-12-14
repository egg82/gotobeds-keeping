"""The Saltcote count (`engine/marsh/saltcote.py`), its content checks (`content/when_checks.py`) and the simulator's
check that it comes true (`sim/story/saltcote.py`). The calendar is build.py's with Cobb on Thursdays (days 4, 11, 18, 25)."""
from dataclasses import replace

import pytest

from gotobeds_app.content import check_saltcote
from gotobeds_app.engine import (NO_CONTENT, Assessor, Child, Days, PlayedDay, Saltcote, Scene, Slot, Stage, State, When,
                                 World, calendar_from_data, children_standing, hold_band, saltcote_count, saltcote_counted)
from gotobeds_app.sim.branches.steering.saltcote import saltcote_states
from gotobeds_app.sim.story.saltcote import check_count
from tests.marsh_contract.build import calendar_data

LAW = Assessor("cobb", (Stage("weighs", "weighs", "weighs your stock", 2, "weighs", "draft"),), (), "draft")
KEPT = When("fork", ("seen",))
"""The girl stands while the fork scene was seen; her walk home comes while it was not."""
COUNT = Saltcote(18, 40, 41, (Child("girl", KEPT, "draft", home="walk"),), "draft")


def _day(day: int, *beats: str) -> PlayedDay:
    return PlayedDay(day, {Slot.MORNING: beats, Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")


NOT_KEPT = ("fork", "unmet")
"""Stands for no result: the fork never came."""
SCENES = (Scene("fork", (), (), "draft"), Scene("walk", (), (), "draft", when=When("fork", ("unmet",))))
DAYS = Days((_day(3, "fork"), _day(9, "walk")), ())


def world(count: Saltcote = COUNT, days: Days = DAYS) -> World:
    data = calendar_data()
    data["events"].append({"id": "cobb", "name": "Cobb", "hour": 10, "when": {"weekdays": ["thursday"]}})
    return World(calendar_from_data(data), replace(NO_CONTENT, assessor=LAW, saltcote=count, scenes=SCENES, days=days))


def on(day: int, *results: tuple[str, str]) -> State:
    return State(seed=0, day=day, slot=Slot.MORNING, hours_left=4, turn=0, results=tuple(r for r in results if r != NOT_KEPT))


def test_the_count_is_the_base_and_every_child_still_standing() -> None:
    w = world()
    assert saltcote_count(on(20, ("fork", "seen")), w) == 41 and children_standing(on(20, ("fork", "seen")), w) == ("girl",)
    assert saltcote_count(on(20, NOT_KEPT), w) == 40 and children_standing(on(20), w) == ()
    assert saltcote_count(on(20), World(w.calendar)) is None, "no count content, nobody counts"


def test_it_is_shown_from_the_count_day_morning() -> None:
    w = world()
    assert saltcote_counted(on(17, ("fork", "seen")), w) is None
    assert saltcote_counted(on(18, ("fork", "seen")), w) == 41


@pytest.mark.parametrize(("state", "band"), [(on(17, ("fork", "seen")), "none"), (on(18, NOT_KEPT), "forty"), (on(18, ("fork", "seen")), "forty_one")])
def test_a_when_on_the_saltcote_reads_the_count_cobb_has_taken(state: State, band: str) -> None:
    assert hold_band(state, world(), "saltcote") == band


def test_a_run_steered_to_a_count_band_aims_each_childs_beat_to_stand_or_not() -> None:
    w = world()
    assert saltcote_states(w, "forty_one") == (("fork", "seen"),) and saltcote_states(w, "forty") == (("fork", "declined"),)
    assert saltcote_states(w, "none") == () and saltcote_states(World(w.calendar), "forty") == ()


def test_a_count_with_no_band_is_an_error_not_a_band() -> None:
    other = Saltcote(18, 39, 40, COUNT.children, "draft")
    with pytest.raises(ValueError, match="39"):
        hold_band(on(18, NOT_KEPT), world(other), "saltcote")


def test_a_count_that_moves_after_its_day_and_a_walk_home_that_disagrees_are_both_caught() -> None:
    w = world()
    assert check_count(on(18, ("fork", "seen")), on(18, ("fork", "seen")), w) == []
    moved = check_count(on(18, ("fork", "seen")), on(18, NOT_KEPT), w)
    assert [v.detail for v in moved] == ["the count moved from 41 to 40 after the count day"]
    assert check_count(on(9, NOT_KEPT, ("walk", "seen")), on(10, NOT_KEPT, ("walk", "seen")), w) == []
    unseen = check_count(on(9, NOT_KEPT), on(10, NOT_KEPT), w)
    assert [v.detail for v in unseen] == ["girl counted gone but its walk home never came"]
    walked = check_count(on(9, ("fork", "seen"), ("walk", "seen")), on(10, ("fork", "seen"), ("walk", "seen")), w)
    assert [v.detail for v in walked] == ["girl counted standing but its walk home came"]
    assert check_count(on(10, NOT_KEPT), on(11, NOT_KEPT), w) == [], "checked once, as its day passes"


def _problems(count: Saltcote, days: Days = DAYS) -> list[tuple[str, str]]:
    w = world(count, days)
    return [(p.where, p.reason) for p in check_saltcote(w.content, w.calendar, {}, {})]


def test_the_shipped_shape_is_sound() -> None:
    assert _problems(COUNT) == []


@pytest.mark.parametrize(("count", "found"), [
    (replace(COUNT, day=19), [("saltcote.day", "not_visit_day")]),
    (replace(COUNT, children=(Child("girl", KEPT, "draft", home="gone"),)), [("saltcote.children[0].home", "unknown_id")]),
    (replace(COUNT, day=4), [("saltcote.children[0].home", "home_after_count")]),
    (replace(COUNT, children=(Child("girl", When("fork", ("unmet",)), "draft"),)), [("saltcote.children[0].stands.is[0]", "unsettled_state")]),
    (replace(COUNT, children=(Child("girl", When("fork", ("held",)), "draft"),)), [("saltcote.children[0].stands.is[0]", "unknown_state")]),
    (replace(COUNT, children=(Child("girl", When("nobody", ("seen",)), "draft"),)), [("saltcote.children[0].stands.beat", "unknown_id")]),
    (replace(COUNT, children=(Child("girl", When(None, ("near",), hold="spread"), "draft"),)), [("saltcote.children[0].stands", "unsettled_state")]),
])
def test_a_count_that_could_change_after_it_is_shown_is_refused(count: Saltcote, found: list[tuple[str, str]]) -> None:
    assert _problems(count) == found


def test_a_child_on_a_beat_no_day_places_is_refused() -> None:
    assert ("saltcote.children[0].stands", "decided_after_count") in _problems(COUNT, Days((_day(9, "walk"),), ()))
