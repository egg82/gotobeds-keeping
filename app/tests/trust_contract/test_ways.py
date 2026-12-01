"""A patron's way back to Ebba, one page of her notes (`engine/standing/ways.py`, `engine/passing/reach.py`), on the
shipped content: its pieces fill as the patron is served, and `reach` says whether it can still be finished, names the
last chance while there is one, and never calls a way closed that a player can still finish."""
from dataclasses import replace

from gotobeds_app.engine import (
    Choose, EndSlot, Next, Serve, State, World, apply, counter, new_game, pieces, progress, reach, way_patrons,
)
from gotobeds_app.engine.content import When
from gotobeds_app.engine.passing.reach import possible
from gotobeds_app.sim import play
from gotobeds_app.sim.main import target_day
from tests.sim_contract.lib import library

TONIC = Serve("bryony_gran_tired", "gran_tired", "tonic")
CORDIAL = Serve("bryony_gran_tired", "gran_low", "cordial")


def _world() -> World:
    return library().world()


def _until(state: State, world: World, beat: str) -> State:
    while counter(state, world) != beat:
        state = apply(state, Next() if counter(state, world) else EndSlot(), world)
    return state


def test_a_page_per_patron_with_ebbas_own_counted_in_neither() -> None:
    w = _world()
    assert way_patrons(w) == ("bryony", "wat", "abner", "lettice")
    start = new_game(1, w)
    assert progress(start, w, "bryony") == (0, 5)
    assert [e.hand for e in pieces(w, "abner")] == ["ebba", "ebba", "mine"] and progress(start, w, "abner") == (0, 1)
    assert [e.id for e in pieces(w, "bryony") if e.finishes] == ["bryony_way_offer"]


def test_the_page_fills_as_she_is_served() -> None:
    w = _world()
    s = _until(apply(new_game(1, w), TONIC, w), w, "walk_to_third_post")
    assert progress(s, w, "bryony") == (0, 5)
    assert progress(apply(s, Next(), w), w, "bryony") == (1, 5)


def test_at_the_start_the_way_is_open_and_no_one_visit_decides_it() -> None:
    r = reach(new_game(1, _world()), _world(), "bryony")
    assert r is not None and (r.finished, r.open, r.risk, r.by) == (False, True, None, None)


def test_doing_only_what_she_asked_leaves_toms_cough_as_the_last_chance() -> None:
    w = _world()
    r = reach(apply(new_game(1, w), TONIC, w), w, "bryony")
    assert r is not None and (r.open, r.risk, r.by) == (True, "bryony_tom_cough", 7)  # placed day 4, due in 3


def test_missing_the_real_problem_twice_closes_it() -> None:
    w = _world()
    s = _until(apply(new_game(1, w), CORDIAL, w), w, "bryony_tom_cough")
    before = reach(s, w, "bryony")
    assert before is not None and (before.open, before.risk) == (True, "bryony_tom_cough")
    shut = reach(apply(s, Serve("bryony_tom_cough", "tom_chesty", "cough_draught"), w), w, "bryony")
    assert shut is not None and (shut.finished, shut.open) == (False, False)


def test_letting_her_ask_for_gran_closes_it_however_close_she_is() -> None:
    w = _world()
    s = _until(new_game(1, w), w, "bryony_keep_gran")
    s = replace(s, trust=(("bryony", 9),))
    before = reach(s, w, "bryony")
    assert before is not None and before.open
    shut = reach(apply(s, Choose("bryony_keep_gran", "bryony_asked"), w), w, "bryony")
    assert shut is not None and not shut.open
    kept = reach(apply(s, Choose("bryony_keep_gran", "you_asked"), w), w, "bryony")
    assert kept is not None and kept.open


def test_the_diligent_player_finishes_her_way_and_the_page_says_so() -> None:
    lib = library()
    run = play(lib, 1, "diligent", target_day(lib))
    w = lib.world()
    assert run.failures == ()
    r = reach(run.state, w, "bryony")
    assert r is not None and (r.finished, r.open) == (True, True)
    assert progress(run.state, w, "bryony") == (5, 5)


def test_a_way_with_no_finishing_piece_says_nothing() -> None:
    w = _world()
    assert reach(new_game(1, w), w, "wat") is None


def test_a_beat_settled_elsewhere_can_no_longer_stand_where_a_when_wants_it() -> None:
    w = _world()
    served = apply(new_game(1, w), CORDIAL, w)
    assert not possible(served, w, When("bryony_gran_tired", ("bryony_sleep_tea",)))
    assert possible(served, w, When("bryony_gran_tired", ("gran_cordial",)))
    assert possible(new_game(1, w), w, When("bryony_gran_tired", ("bryony_sleep_tea",)))
