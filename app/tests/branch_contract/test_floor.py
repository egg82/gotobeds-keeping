"""The route floor (`sim/branches/floor.py`): the routes on file name real content and cover every ending, the held list
names only real single points of failure, and the check goes red on a single point of failure that is not held and on a
held line that no longer fails. The full floor runs in the nightly simulator; here only a run short enough for the
per-test ceiling."""
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, State, World, standing, visit_from_data
from gotobeds_app.services import shipped
from gotobeds_app.sim.branches import floor
from gotobeds_app.sim.branches.floor import Floor, check_floor, counts_toward, held, targets
from gotobeds_app.sim.branches.routes import bad_aims, load_routes, missing

DATA = Path(__file__).parents[2] / "gotobeds_app" / "content" / "data"
BRYONY_WAY_DAY = 90
"""The morning after Bryony offers Ebba's way, the day 89 scene that finishes her way."""
LETTICE_COAT_DAY = 33
"""A day after Lettice's coat visit, which waits ten days on her dream."""


def test_every_route_names_real_visits_and_states_and_every_ending_has_one():
    w = shipped().world()
    routes = load_routes(w)
    assert routes and {r.name: bad_aims(w, r) for r in routes if bad_aims(w, r)} == {}
    endings = w.content.endings
    assert endings is not None
    assert {r.to for r in routes} == {e.id for e in endings.endings}


def test_every_held_line_names_a_target_and_a_visit_counting_toward_it():
    w = shipped().world()
    visits = {v.id: v for v in w.content.visits}
    lines = held()
    assert all(t in targets(w) and b in visits and counts_toward(w, t, visits[b]) for t, b in lines)
    assert all(issue > 0 for issue in lines.values())


def test_a_visit_fixed_by_date_never_counts():
    w = shipped().world()
    visit = next(v for v in w.content.visits if v.id == "bryony_gran_tired")
    assert counts_toward(w, "way:bryony", visit)
    assert not counts_toward(w, "way:bryony", replace(visit, fixed_by_date=True))


def test_an_exempt_ending_counts_no_visit_and_only_the_marsh_and_spread_thin_are_exempt():
    w = shipped().world()
    endings = w.content.endings
    assert endings is not None
    assert {e.id for e in endings.endings if e.exempt} == {"into_the_marsh", "spread_thin"}
    visit = next(v for v in w.content.visits if v.id == "bryony_gran_tired")
    assert counts_toward(w, "nine_nights", visit)
    marked = tuple(replace(e, exempt=True, reach=None) if e.id == "nine_nights" else e for e in endings.endings)
    exempt = replace(w, content=replace(w.content, endings=replace(endings, endings=marked)))
    assert not counts_toward(exempt, "nine_nights", visit)


def test_a_floor_fails_unheld_and_stale_never_held_and_failing():
    assert len(Floor("led_home", "bryony_gran_tired", None).failures) == 1
    assert Floor("led_home", "bryony_gran_tired", None, held=9).failures == ()
    assert len(Floor("led_home", "bryony_gran_tired", "a route", held=9).failures) == 1
    assert Floor("led_home", "bryony_gran_tired", "a route").failures == ()
    assert len(Floor("led_home", None, None).failures) == 1


def test_a_single_point_of_failure_not_held_fails(monkeypatch: pytest.MonkeyPatch):
    """Bryony's way needs both her first visits for close trust by day 89; one is enough to show it, so the run with the
    other let go is skipped to stay under the ceiling."""
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.to == "nine_nights")
    def one(world: World, state: State, target: str) -> tuple[str, ...]:
        return ("bryony_gran_tired",)

    monkeypatch.setattr(floor, "counting", one)
    checked = check_floor(shipped(), (route,), {}, frozenset({"way:bryony"}), day=BRYONY_WAY_DAY)
    assert [(f.beat, f.saved_by is not None) for f in checked.floors] == [(None, True), ("bryony_gran_tired", False)]
    assert [f.violation.detail for f in checked.failures] == ["way:bryony reached by no route with bryony_gran_tired let go"]


def test_a_prerequisite_that_meets_no_target_is_let_go_too_and_fails_unheld(monkeypatch: pytest.MonkeyPatch):
    """Lettice's coat waits on her dream being confessed. Counting only the coat, and the target reached only with the
    coat served, the dream is a prerequisite that counts toward nothing itself: let go, the coat never comes."""
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.name == "Lettice confesses")

    def coat_only(world: World, state: State, target: str) -> tuple[str, ...]:
        return ("lettice_coat",)

    def coat_served(world: World, state: State, target: str) -> bool:
        return standing(state, "lettice_coat") == "coat_burns"

    monkeypatch.setattr(floor, "counting", coat_only)
    monkeypatch.setattr(floor, "reached", coat_served)
    checked = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY)
    assert [f.beat for f in checked.floors] == [None, "lettice_coat", "lettice_dream"]
    assert [f.violation.detail for f in checked.failures] == [
        "led_home reached by no route with lettice_coat let go", "led_home reached by no route with lettice_dream let go"]


def test_a_target_no_route_reaches_and_a_held_line_no_longer_checked_both_fail():
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.to == "nine_nights")
    unreached = missing(missing(route, "bryony_tom_cough", "diagnosis"), "bryony_tom_again", "diagnosis")
    checked = check_floor(shipped(), (unreached,), {("way:bryony", "bryony_keep_gran"): 2}, frozenset({"way:bryony"}),
                          day=BRYONY_WAY_DAY)
    assert sorted(f.violation.detail for f in checked.failures) == [
        "held way:bryony without bryony_keep_gran (#2) is no longer checked; remove it", "way:bryony reached by no route"]
    assert checked.runs == 1


def _raw(visit: str) -> dict[str, Any]:
    return next(v for v in json.loads((DATA / "visits.json").read_text()) if v["id"] == visit)


@pytest.mark.parametrize("visit", ["bryony_gran_tired", "bryony_keep_gran"])
def test_fixed_by_date_parses_on_a_diagnosis_or_ask_visit(visit: str):
    assert not visit_from_data(_raw(visit)).fixed_by_date
    assert visit_from_data({**_raw(visit), "fixed_by_date": True}).fixed_by_date


def test_fixed_by_date_is_refused_on_a_trade():
    with pytest.raises(ContentFormatError):
        visit_from_data({**_raw("bryony_reed_cuts"), "fixed_by_date": True})
