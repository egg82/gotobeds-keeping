"""Releasing (`back_room/release.py`), end to end through the real unthreading rules: a visit owed a releasing is done at
night, the next morning is slept through (shut, passed on its own, its visitors coming in the afternoon), and a whole
releasing takes the ring off the wall while a partial one leaves it. The cases are the mock-up's guided First and its
Maud's keeping (`tests/minigames/unthread/sample.py`), played as the content package's `RingRelease`."""
from typing import Any

from gotobeds_app.content.keeping import RingRelease
from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, Next, Refused, Serve, Slot, State, Unthread, Wait, World, apply, content_from_data, counter,
    from_wire, is_shut, mornings_slept, new_game, release_work, to_wire, trust,
)
from gotobeds_app.engine.endings.fixed import fixed_everything
from tests.back_room_contract.build import Case
from tests.ending_contract.shipped_walk import fates_met, shipped_world
from tests.minigames.unthread.sample import first, maud
from tests.visits_contract.build import calendar, refusal, to_slot

WHOLE = ("lead",)
HEM = ("lead", "button", "abner")


def _content() -> dict[str, Any]:
    on = {"o_renew": {"meets": "request", "line": "l", "releases": "first"},
          "o_real": {"meets": "real_problem", "line": "l", "releases": "maud"},
          "o_odd": {"meets": "neither", "line": "l"}, "o_tea": {"meets": "neither", "line": "l"}}
    visit = {"id": "v_pat", "villager": "pat", "kind": "diagnosis", "source": "draft", "case": "case", "due_in_days": 2,
             "request": ["l"], "on_outcome": on, "hangs": ["r"]}
    reg = {k: v for k, v in visit.items() if k != "hangs"} | {
        "id": "v_reg", "villager": "reg", "on_outcome": {"o_odd": {"meets": "neither", "line": "l"}}, "due_in_days": 3}
    return {
        "villagers": [{"id": "pat", "name": "Pat", "role": "patron", "source": "draft"},
                      {"id": "reg", "name": "Reg", "role": "regular", "source": "draft"}],
        "ingredients": [], "remedies": [], "recipes": [], "scenes": [], "visits": [visit, reg],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "text": "l", "source": "draft"}],
        "days": {"played": [{"day": 1, "morning": ["v_pat"], "afternoon": [], "night": [], "source": "draft"},
                            {"day": 2, "morning": ["v_reg"], "afternoon": [], "night": [], "source": "draft"}],
                 "unplaced": []},
        "rings": [{"id": "r", "name": "R", "subject": "R", "strip": "R", "villager": "pat", "kept": None, "threading": "k", "due": "02-05", "holders": ["pat"],
                   "source": "draft"}],
    }


def world() -> World:
    return World(calendar(), content_from_data(_content()), {"case": Case()}, {},
                 {"first": RingRelease("r", first()), "maud": RingRelease("r", maud())})


def owed(w: World, remedy: str = "renew") -> State:
    return to_slot(apply(new_game(1, w), Serve("v_pat", "c1", remedy), w), w, 1, "night")


def test_a_serve_whose_reply_releases_leaves_the_visit_owed_that_releasing() -> None:
    w = world()
    [entry] = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w).ledger
    assert (entry.visit, entry.outcome, entry.releases, entry.works, entry.owes) == ("v_pat", "o_renew", "first", None, None)


def test_the_listing_is_the_commit_preview_it_names_the_morning_slept_and_who_comes_later() -> None:
    w = world()
    [work] = release_work(owed(w), w)
    assert (work.visit, work.release, work.ring, work.due, work.hours, work.sleeps, work.later, work.refused) == (
        "v_pat", "first", "r", 3, NIGHT_WORK_HOURS, 2, ("v_reg",), None)
    [before] = release_work(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w)
    assert before.refused == "not_night"


def test_a_whole_releasing_ends_the_keeping_and_sleeps_through_the_next_morning() -> None:
    w = world()
    night = owed(w)
    after = apply(night, Unthread("v_pat", WHOLE), w)
    assert after.hours_left == night.hours_left - NIGHT_WORK_HOURS
    assert after.ledger == () and after.results[-1] == ("v_pat", "supper_freed")
    assert after.wall == () and after.released == (("r", "released"),)
    assert after.slept == (2,) and mornings_slept(after) == 1
    assert trust(after, "pat") > trust(night, "pat")
    assert is_shut(after, w, 2, Slot.MORNING) and not is_shut(after, w, 2, Slot.AFTERNOON)


def test_the_slept_morning_passes_on_its_own_and_its_visitor_comes_in_the_afternoon() -> None:
    w = world()
    after = apply(apply(owed(w), Unthread("v_pat", WHOLE), w), from_wire("end_slot", {}), w)
    assert (after.day, after.slot) == (2, Slot.AFTERNOON)
    assert counter(after, w) == "v_reg"
    gone = apply(after, Next(), w)
    assert [o.visit for o in gone.ledger] == ["v_reg"]


def test_a_whole_releasing_records_releasing_and_leaves_everyone_else_all_right_open() -> None:
    w = world()
    night = fates_met(owed(w))
    assert fixed_everything(night, shipped_world())
    after = apply(night, Unthread("v_pat", WHOLE), w)
    assert after.workings == (*night.workings, (night.day, "releasing")) and fixed_everything(after, shipped_world())


def test_a_partial_releasing_leaves_the_ring_on_the_wall_let_out() -> None:
    w = world()
    night = owed(w, "real")
    after = apply(night, Unthread("v_pat", HEM), w)
    assert after.results[-1] == ("v_pat", "wed_freed")
    assert [h.ring for h in after.wall] == ["r"] and after.released == ()
    assert (after.wall[0].off, after.wall[0].settled) == (HEM, ("wed",))
    assert after.slept == (2,)


def test_unthread_refusals_come_in_order_and_change_nothing() -> None:
    w = world()
    s = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)
    assert refusal(new_game(1, w), Unthread("v_pat", WHOLE), w) == "no_release"
    assert refusal(s, Unthread("v_pat", WHOLE), w) == "not_night"
    night = to_slot(s, w, 1, "night")
    assert refusal(apply(night, Wait(1), w), Unthread("v_pat", WHOLE), w) == "not_enough_hours"
    assert refusal(night, Unthread("v_pat", ("nope",)), w) == "unknown_charm"
    assert refusal(night, Unthread("v_pat", ("lead", "lead")), w) == "charm_gone"
    assert refusal(night, Unthread("v_pat", ("thread",)), w) == "unreleased"
    assert refusal(night, Unthread("v_pat", ()), w) == "unreleased"


def test_the_command_round_trips_on_the_wire() -> None:
    command = Unthread("v_pat", HEM)
    assert from_wire(*to_wire(command)) == command
    assert to_wire(command) == ("unthread", {"visit": "v_pat", "charms": list(HEM)})
    bads: list[dict[str, object]] = [{"visit": "v"}, {"visit": "v", "charms": [1]}, {"visit": "v", "charms": [], "x": 1}]
    for bad in bads:
        try:
            from_wire("unthread", bad)
        except Refused as refused:
            assert refused.reason == "bad_payload"
        else:
            raise AssertionError(bad)
