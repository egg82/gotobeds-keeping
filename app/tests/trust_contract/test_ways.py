"""A patron's way back to Ebba, one page of her notes (`engine/standing/ways.py`, `engine/passing/reach.py`), on the
shipped content: its pieces fill as the patron is served, and `reach` says whether it can still be finished, names the
last chance while there is one, and never calls a way closed that a player can still finish."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import (
    Choose, EndSlot, Next, Reach, Serve, State, World, apply, counter, new_game, on_calendar, pieces, progress, reach, way_patrons,
)
from gotobeds_app.engine.content import When
from gotobeds_app.engine.passing.reach import possible
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import pinned
from gotobeds_app.sim.main import target_day
from gotobeds_app.sim.players import PLAYERS
from tests.sim_contract.lib import library
from tests.trust_contract.build import data, with_trust
from tests.trust_contract.build import world as trust_world
from tests.guided import unheld

TONIC = Serve("bryony_gran_tired", "gran_tired", "tonic")
CORDIAL = Serve("bryony_gran_tired", "gran_low", "cordial")
DRAUGHT = Serve("bryony_tom_cough", "tom_chesty", "cough_draught")


def _world() -> World:
    return library().world()


def _until(state: State, world: World, beat: str) -> State:
    while counter(state, world) != beat:
        state = apply(state, unheld(state, world, Next() if counter(state, world) else EndSlot()), world)
    return state


def _twin_missed(state: State) -> State:
    """`state` with her day-37 second chance already answered with the wrong remedy: it comes only when her first visit
    was not met, and would otherwise make up for both early visits."""
    return replace(state, results=(*state.results, ("bryony_friend_awake", "bryony_drops_again")))


def test_a_page_per_patron_with_ebbas_own_counted_in_neither() -> None:
    w = _world()
    assert way_patrons(w) == ("bryony", "wat", "abner", "lettice")
    start = new_game(1, w)
    assert progress(start, w, "bryony") == (0, 5)
    assert [e.hand for e in pieces(w, "abner")] == ["ebba", "mine", "mine"] and progress(start, w, "abner") == (0, 2)
    assert [e.id for e in pieces(w, "bryony") if e.finishes] == ["bryony_way_offer"]


def test_the_page_fills_as_she_is_served() -> None:
    w = _world()
    s = _until(apply(new_game(1, w), TONIC, w), w, "walk_to_third_post")
    assert progress(s, w, "bryony") == (0, 5)
    assert progress(apply(s, Next(), w), w, "bryony") == (1, 5)


def test_at_the_start_the_way_is_open_and_no_one_visit_decides_it() -> None:
    r = reach(new_game(1, _world()), _world(), "bryony")
    assert r is not None and (r.finished, r.open, r.risk, r.by) == (False, True, None, None)


def test_missing_both_real_problems_and_the_second_chance_leaves_keeping_gran_as_the_last_chance() -> None:
    w = _world()
    s = apply(new_game(1, w), CORDIAL, w)
    early = reach(s, w, "bryony")
    assert early is not None and (early.open, early.risk) == (True, None)  # Tom's cough or Gran's keeping can make it up
    s = apply(_until(s, w, "bryony_tom_cough"), DRAUGHT, w)
    unseen = reach(s, w, "bryony")
    assert unseen is not None and (unseen.open, unseen.risk) == (True, None)  # Gran's visit is not on the calendar yet
    while not on_calendar(s, w, "bryony_keep_gran"):
        s = apply(s, Next() if counter(s, w) else EndSlot(), w)
    assert s.day == 17  # the calendar shows a week, today included: day 23 first shows on day 17
    assert reach(s, w, "bryony") == Reach(finished=False, open=True)  # her second chance on day 37 can make it up too
    r = reach(_twin_missed(s), w, "bryony")
    assert r is not None and (r.open, r.risk, r.by) == (True, "bryony_keep_gran", 30)  # placed day 23, due in 7


def test_letting_gran_go_unkept_after_all_three_closes_it() -> None:
    w = _world()
    s = _until(apply(_until(apply(new_game(1, w), CORDIAL, w), w, "bryony_tom_cough"), DRAUGHT, w), w, "bryony_keep_gran")
    shut = reach(_twin_missed(apply(s, Next(), w)), w, "bryony")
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


@pytest.mark.parametrize("day", [110, pytest.param(None, marks=pytest.mark.nightly)], ids=["by day 110", "to the last played day"])
def test_the_diligent_player_finishes_her_way_and_the_page_says_so(day: int | None) -> None:
    """Her page fills by day 110; the sixth piece, Ebba's own, comes only after the chapter skip, so the nightly plays the
    whole game to see the page full with it."""
    lib = library()
    run = play(lib, 1, "diligent", day or target_day(lib), using=pinned(PLAYERS["diligent"], (("bryony_keep_gran", "you_asked"),)), checked=False)
    w = lib.world()
    assert run.failures == ()
    r = reach(run.state, w, "bryony")
    assert r is not None and (r.finished, r.open) == (True, True)
    done, total = progress(run.state, w, "bryony")
    assert done == total == (5 if day else 6)


def test_a_way_with_no_finishing_piece_says_nothing() -> None:
    w = _world()
    g = w.content.grimoire
    unfinished = replace(g, entries=tuple(replace(e, finishes=False) if e.id == "lettice_way_cups" else e for e in g.entries))
    bare = replace(w, content=replace(w.content, grimoire=unfinished))
    assert reach(new_game(1, w), w, "lettice") is not None
    assert reach(new_game(1, bare), bare, "lettice") is None


def test_a_beat_settled_elsewhere_can_no_longer_stand_where_a_when_wants_it() -> None:
    w = _world()
    served = apply(new_game(1, w), CORDIAL, w)
    assert not possible(served, w, When("bryony_gran_tired", ("bryony_sleep_tea",)))
    assert possible(served, w, When("bryony_gran_tired", ("gran_cordial",)))
    assert possible(new_game(1, w), w, When("bryony_gran_tired", ("bryony_sleep_tea",)))


def _pat_world(*later: tuple[str, dict[str, Any] | None]) -> World:
    """The trust contract's world with `pat`'s visit on day 1, each of `later` (id, `when`) a copy of it on day 5, and a
    way for `pat` finished by `s_close`, which comes on day 9 only while `pat` is close."""
    d = data()
    base = {k: x for k, x in next(v for v in d["visits"] if v["id"] == "v_pat").items() if k != "hangs"}
    d["visits"] += [{**base, "id": ident, **({"when": when} if when else {})} for ident, when in later]
    d["days"]["played"] = [
        {"day": 1, "morning": ["v_pat"], "afternoon": [], "night": [], "source": "draft"},
        {"day": 5, "morning": [ident for ident, _ in later], "afternoon": [], "night": [], "source": "draft"},
        {"day": 9, "morning": ["s_close"], "afternoon": [], "night": [], "source": "draft"}]
    d["grimoire"] = {"tags": [], "entries": [{"id": "fin", "about": {"way": "pat"}, "hand": "mine", "kind": "fact",
                                              "text": "t", "learned": {"beat": "s_close", "is": ["seen"]},
                                              "finishes": True, "source": "draft"}]}
    return trust_world(d)


def test_visits_only_one_of_which_can_come_count_once() -> None:
    w = _pat_world(("v_a", {"beat": "v_pat", "is": ["o_real"]}), ("v_b", {"beat": "v_pat", "is": ["o_odd", "none"]}))
    start = new_game(1, w)
    assert reach(with_trust(start, -1), w, "pat") == Reach(finished=False, open=True, risk="v_pat", by=3)
    assert reach(with_trust(start, -2), w, "pat") == Reach(finished=False, open=False)  # 2 + 2 at most, never 2 + 2 + 2


def test_a_visit_that_only_moves_trust_can_be_the_last_chance() -> None:
    w = _pat_world(("v_c", None))
    start = new_game(1, w)
    assert reach(with_trust(start, 1), w, "pat") == Reach(finished=False, open=True)
    assert reach(with_trust(start, -1), w, "pat") == Reach(finished=False, open=True, risk="v_pat", by=3)


def test_once_the_last_years_are_paid_every_way_reads_closed_before_the_walk() -> None:
    w = _world()
    start = new_game(1, w)
    room = replace(start, workings=((1, "keeping"),) * 7)  # 42 years: the walk is not set
    walking = replace(start, workings=((1, "keeping"),) * 8)  # 52 years: the walk is tomorrow's dawn
    assert all(r is not None and r.open for r in (reach(room, w, p) for p in way_patrons(w)))
    assert [reach(walking, w, p) for p in way_patrons(w)] == [Reach(finished=False, open=False)] * 4
