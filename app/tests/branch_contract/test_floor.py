"""The route floor (`sim/branches/floor.py`): the routes on file name real content and cover every ending, the held list
names only real single points of failure, and the check goes red on a single point of failure that is not held and on a
held line that no longer fails. The full floor runs in the nightly simulator; here only a run short enough for the
per-test ceiling."""
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.engine import (
    SLOT_HOURS, ContentFormatError, Next, Open, Slot, State, World, standing, visit_from_data,
)
from gotobeds_app.services import shipped
from gotobeds_app.sim import readout as readout_module
from gotobeds_app.sim.branches import floor, floor_runs
from gotobeds_app.sim.branches.floor import Floor, check_floor, counts_toward, held, targets
from gotobeds_app.sim.branches.routes import bad_aims, load_routes, missing
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.violation import SQUEEZE_UNRULED

DATA = Path(__file__).parents[2] / "gotobeds_app" / "content" / "data"
WAT_WAY_DAY = 152
"""Two days after Wat's teaching, the day 150 visit that finishes his way."""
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
    """The target stands for one reached only with Lettice's coat burnt, and nothing but the coat counts toward it: let
    go, no route reaches it. Played to the day after the coat, so the run stays under the ceiling."""
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.name == "Lettice confesses")

    def coat_only(world: World, state: State, target: str) -> tuple[str, ...]:
        return ("lettice_coat",)

    def coat_served(world: World, state: State, target: str) -> bool:
        return standing(state, "lettice_coat") == "coat_burns"

    def none(world: World, state: State, counted: tuple[str, ...]) -> tuple[str, ...]:
        return ()

    monkeypatch.setattr(floor, "counting", coat_only)
    monkeypatch.setattr(floor, "reached", coat_served)
    monkeypatch.setattr(floor, "prerequisites", none)
    checked = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False)
    assert [(f.beat, f.saved_by is not None) for f in checked.floors] == [(None, True), ("lettice_coat", False)]
    assert [f.violation.detail for f in checked.failures] == ["led_home reached by no route with lettice_coat let go"]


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
    checked = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False)
    assert [f.beat for f in checked.floors] == [None, "lettice_coat", "lettice_dream"]
    assert [f.violation.detail for f in checked.failures] == [
        "led_home reached by no route with lettice_coat let go", "led_home reached by no route with lettice_dream let go"]


def test_a_target_no_route_reaches_and_a_held_line_no_longer_checked_both_fail():
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.to == "honest_prices")
    unreached = missing(route, "wat_teaches_calling", "ask")
    checked = check_floor(shipped(), (unreached,), {("way:wat", "wat_kit_grow"): 2}, frozenset({"way:wat"}),
                          day=WAT_WAY_DAY, checked=False)
    assert sorted(f.violation.detail for f in checked.failures) == [
        "held way:wat without wat_kit_grow (#2) is no longer checked; remove it", "way:wat reached by no route"]
    assert checked.runs == 1


def test_the_floor_over_several_jobs_finds_what_one_job_finds_and_still_fails_a_planted_case():
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.name == "Lettice confesses")
    one = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False)
    many = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False, jobs=2)
    assert one.floors and many == one
    unreached = missing(next(r for r in load_routes(w) if r.to == "honest_prices"), "wat_teaches_calling", "ask")
    planted = check_floor(shipped(), (unreached,), {}, frozenset({"way:wat"}), day=WAT_WAY_DAY, checked=False, jobs=2)
    assert [f.violation.detail for f in planted.failures] == ["way:wat reached by no route"]


def _raw(visit: str) -> dict[str, Any]:
    return next(v for v in json.loads((DATA / "visits.json").read_text()) if v["id"] == visit)


@pytest.mark.parametrize("visit", ["bryony_gran_tired", "bryony_keep_gran"])
def test_fixed_by_date_parses_on_a_diagnosis_or_ask_visit(visit: str):
    assert not visit_from_data(_raw(visit)).fixed_by_date
    assert visit_from_data({**_raw(visit), "fixed_by_date": True}).fixed_by_date


def test_fixed_by_date_is_refused_on_a_trade():
    with pytest.raises(ContentFormatError):
        visit_from_data({**_raw("bryony_reed_cuts"), "fixed_by_date": True})


def no_move(state: State, visit: str) -> None:
    return None


def _squeezed(monkeypatch: pytest.MonkeyPatch) -> Readout:
    """A readout that saw Lettice's promise owing sleep tea with a unit set aside for a planted second, and the move to it
    not offered (planted: the engine always offers it)."""
    w = shipped().world()
    before = State(seed=1, day=30, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0)
    two = (Open("lettice_son_walks", 35, "sleep_tea", "boy_sleep_tea"), Open("jory_knocks", 35, "sleep_tea", "jory_sleeps", set_aside=True))
    offered = Readout()
    offered.record(before, replace(before, ledger=two), w, Next())
    assert offered.contested == 0
    monkeypatch.setattr(readout_module, "move_source", no_move)
    readout = Readout()
    readout.record(before, replace(before, ledger=two), w, Next())
    assert readout.contested == 1
    return readout


def test_a_floor_run_with_a_squeeze_and_no_move_offered_fails_on_the_set_aside_rule(monkeypatch: pytest.MonkeyPatch):
    w = shipped().world()
    route = next(r for r in load_routes(w) if r.name == "Lettice confesses")
    clean = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False)
    assert clean.squeezed == 0 and not any(f.violation.invariant == SQUEEZE_UNRULED for f in clean.failures)
    real, squeezed = floor_runs.play, _squeezed(monkeypatch)

    def planted_play(*args: Any, **kwargs: Any) -> Run:
        return replace(real(*args, **kwargs), readout=squeezed)

    monkeypatch.setattr(floor_runs, "play", planted_play)
    planted = check_floor(shipped(), (route,), {}, frozenset({"led_home"}), day=LETTICE_COAT_DAY, checked=False)
    [squeeze] = [f.violation.detail for f in planted.failures if f.violation.invariant == SQUEEZE_UNRULED]
    assert planted.squeezed == planted.runs > 0 and squeeze.startswith(f"{planted.runs} of {planted.runs} floor runs")
    assert "A promised remedy is set aside, and collected" in squeeze


@pytest.mark.parametrize(("works_late", "nights"), [(False, [42, 46, 240]), (True, [42, 46, 243])], ids=["on time", "late"])
def test_a_route_that_works_late_renews_each_ring_on_the_last_night_it_holds_and_keeps_it_when_a_visit_is_let_go(
        works_late: bool, nights: list[int]):
    """Mother Sedge's rings hold one night; Kit's holds four. One route's run per test, to keep each under the ceiling."""
    from gotobeds_app.sim.branches.routes import route_player
    from gotobeds_app.sim.run import play
    lib = shipped()
    late = next(r for r in load_routes(lib.world()) if r.late)
    route = late if works_late else replace(late, late=False)
    renewals = [d for d, kind in play(lib, 1, "late", 246, using=route_player(route), checked=False).state.workings
                if kind == "keeping" and d > 40]
    assert renewals == nights
    assert missing(late, "wat_kit_renewal", "diagnosis").late


def test_a_route_that_works_late_burns_a_forgetting_on_its_due_night_and_still_renews_a_ring_due_before_it():
    from gotobeds_app.sim.branches.routes import route_player
    from gotobeds_app.sim.run import play
    lib = shipped()
    late = next(r for r in load_routes(lib.world()) if r.late and ("lettice_forget", "lettice_forget_owed") in r.aims)
    nights = [[(d, kind) for d, kind in play(lib, 1, "late", 53, using=route_player(r), checked=False).state.workings
               if d > 40] for r in (replace(late, late=False), late)]
    assert nights == [[(42, "keeping"), (44, "forgetting"), (46, "keeping")],
                      [(42, "keeping"), (46, "keeping"), (51, "forgetting")]]
