"""A daylight knot is an everyday ring threading tied at the counter (`content/keeping.py`, `RingKnot`; `FORMS["knot"]`):
the `Daylight` command ties it for the serve hour with the threading's rules, a ring that does not hold is refused for
nothing as the daylight forms' `MISS`, its goal must be a harm, it hangs no ring and records its reply's key (`content/threadings.py`, `check_knots`)."""
from typing import Any

import pytest

from gotobeds_app.api.views.said import said_lines
from gotobeds_app.content import Problem, threadings_from_data
from gotobeds_app.content.daylight import check_daylight
from gotobeds_app.content.keeping import RingKnot
from gotobeds_app.content.threadings import check_knots
from gotobeds_app.engine import MISS, Choose, Daylight, Refused, World, apply, content_from_data
from gotobeds_app.minigames import ring
from tests.back_room_contract.build import Case
from tests.minigames.bottle.test_counter_bottle import bottle_content, here
from tests.visits_contract.build import calendar, refusal

HELD = ("wool", "knot", "rowan")


def knot_data(goal_kind: str = "harm", outcome: str = "tied") -> dict[str, Any]:
    return {"id": "k1", "everyday": True, "places": 3, "goal": "sprain", "holds": {"fast": {"loose": outcome, "rooted": "rooted"}},
            "subjects": [{"id": "sprain", "name": "the sprain", "kind": goal_kind}],
            "charms": [{"id": "wool", "name": "Wool", "kind": "name", "names": "sprain", "rule": "r"},
                       {"id": "knot", "name": "Knot", "kind": "hold", "rule": "r"},
                       {"id": "rowan", "name": "Rowan", "kind": "root", "rule": "r"},
                       {"id": "feather", "name": "Feather", "kind": "free", "rule": "r"}]}


def knot(goal_kind: str = "harm", outcome: str = "tied") -> RingKnot:
    return RingKnot(threadings_from_data([knot_data(goal_kind, outcome)])["k1"])


def content() -> dict[str, Any]:
    data = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"]["tied"] = {**reply, "daylight": {"kind": "knot", "case": "k1", "miss": "l"}}
    data["visits"][0]["on_outcome"]["rooted"] = {**reply, "line": "r", "daylight": {"kind": "knot", "case": "k1", "miss": "l"}}
    data["visits"][0]["picks"][0]["outcome"] = "tied"
    data["lines"].append({"id": "r", "speaker": "wil", "mood": "neutral", "text": "r", "source": "draft"})
    return data


def world() -> World:
    return World(calendar(), content_from_data(content()), {"case": Case()}, knots={"k1": knot()})


def test_a_knot_is_tied_on_an_open_thread_and_a_keeping_is_a_closed_ring() -> None:
    keeping = {k: v for k, v in knot_data().items() if k != "everyday"} | {"id": "k2"}
    cases = threadings_from_data([knot_data(), keeping])
    assert (cases["k1"].open, cases["k2"].open) == (True, False)
    assert ring.winners(cases["k1"]) != ring.winners(cases["k2"])


def test_a_knot_that_does_not_hold_is_refused_for_nothing_as_a_miss() -> None:
    w = world()
    assert refusal(here(w), Daylight("v_wil", ("feather", "wool", "knot")), w) == MISS
    assert not knot().guided, "with no guide, its miss needs the asker's line"
    with pytest.raises(Refused) as missed:
        apply(here(w), Daylight("v_wil", ("feather", "wool", "knot")), w)
    assert missed.value.line == "l", "the refusal carries the reply's miss line for the asker to say"
    assert refusal(here(w), Daylight("v_wil", ("wool", "knot")), w) == "incomplete_plan"
    assert refusal(here(w), Choose("v_wil", "tied"), w) == "daylight_pick"


def test_its_goal_must_be_a_harm() -> None:
    w = world()
    assert check_daylight(w.content, {"knot": {"k1": knot()}}) == ()
    bad = check_daylight(w.content, {"knot": {"k1": knot("villager")}})
    assert [(p.where, p.reason, p.detail) for p in bad] == [
        (f"visits[0].on_outcome.{k}.daylight.case", "not_harm", ("villager",)) for k in ("tied", "rooted")]
    assert knot("animal").reaches == ("animal",) and knot().reaches == ("harm",)


def test_it_hangs_no_ring_and_records_its_replys_key() -> None:
    w = world()
    cases = threadings_from_data([knot_data()])
    assert check_knots(w.content, cases, frozenset({"k1"})) == ()
    mismatched = threadings_from_data([knot_data(outcome="other")])
    assert check_knots(w.content, mismatched, frozenset({"k1"})) == (
        Problem("visits[0].on_outcome.tied.daylight.case", "outcome_mismatch"),
        Problem("visits[0].on_outcome.tied.daylight.case", "outcome_unreplied", ("other",)))
    data = content() | {"rings": [{"id": "r1", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "wil", "kept": None, "threading": "k1", "holders": ["wil"],
                                "source": "draft"}]}
    hung = check_knots(content_from_data(data), cases, frozenset({"k1"}))
    assert hung == (Problem("rings[0].threading", "everyday_threaded"),)
    assert check_knots(w.content, cases, frozenset()) == (), "a night threading is not a knot: daylight's unknown_id"


def test_a_rooted_tie_records_and_says_the_rooted_reply_and_a_loose_one_the_loose_reply() -> None:
    w = world()
    rooted = apply(here(w), Daylight("v_wil", ("rowan", "wool", "knot")), w)
    assert rooted.results[-1] == ("v_wil", "rooted")
    said, _ = said_lines(here(w), rooted, Daylight("v_wil", ("rowan", "wool", "knot")), w)
    assert [x.id for x in said][-1] == "r"
    loose = apply(here(w), Daylight("v_wil", HELD), w)
    assert loose.results[-1] == ("v_wil", "tied")
    assert [x.id for x in said_lines(here(w), loose, Daylight("v_wil", HELD), w)[0]][-1] == "l"


def test_an_unguided_knot_winning_rooted_and_loose_must_split_its_hold() -> None:
    w = world()
    one = threadings_from_data([knot_data() | {"holds": {"fast": "tied"}}])
    assert Problem("threadings.k1.holds", "one_outcome") in check_knots(w.content, one, frozenset({"k1"}))
    unreplied = content()
    del unreplied["visits"][0]["on_outcome"]["rooted"]
    assert check_knots(content_from_data(unreplied), threadings_from_data([knot_data()]), frozenset({"k1"})) == (
        Problem("visits[0].on_outcome.tied.daylight.case", "outcome_unreplied", ("rooted",)),)


def test_a_split_hold_names_two_outcomes_and_both_ties_must_be_reachable() -> None:
    plain = {k: v for k, v in knot_data().items() if k != "everyday"}
    case = ring.case_from_data(plain)
    assert (dict(case.holds), dict(case.rooted)) == ({"fast": "tied"}, {"fast": "rooted"})
    with pytest.raises(ring.CaseFormatError) as same:
        ring.case_from_data(plain | {"holds": {"fast": {"loose": "x", "rooted": "x"}}})
    assert (same.value.where, same.value.reason) == ("holds.fast.rooted", "same_outcome")
    short = threadings_from_data([knot_data() | {"places": 2}])["k1"]
    assert "unreachable_hold" in ring.check_case(short).failures, "two places never root the goal and hold it"
