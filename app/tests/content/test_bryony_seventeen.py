"""Bryony asks to be kept at seventeen, as shipped (story bible, "Bryony Teale", her last paragraph; rulings on #91 and
#96): at the May fair a close Bryony who has asked before asks for her own keeping, due before her birthday ten days
off. She is the asker, so the shopkeeper cannot ask it for her; she pays her terms, a sundew or nothing; the ring hangs
a year from the night it is threaded; and when she next comes in, on day 120, she answers what became of it. Each run
plays the shipped content with the steered simulator player, every invariant checked on the way."""
from functools import cache

import pytest

from gotobeds_app.engine import band, expected_on, new_game
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run

LIB = shipped()
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISIT = next(v for v in LIB.content.visits if v.id == "bryony_asks_seventeen")
CLOSE_AND_ASKED = (("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"),
                   ("bryony_keep_gran", "bryony_asked"))
"""Bryony's first three visits served for her real problem and Gran kept at her own asking: close and asked at the fair."""
LATER = ("echo_bryony_asks_seventeen", "bryony_eighteen_anyway", "bryony_seventeen_sundew", "bryony_seventeen_nothing")


@cache
def run(aim: str) -> Run:
    aims: tuple[Aim, ...] = (*CLOSE_AND_ASKED, ("bryony_asks_seventeen", aim))
    return play(LIB, 1, "steered", DAYS["bryony_seventeen_sundew"] + 1, using=steered(aims))


def test_the_fair_asks_before_her_birthday_and_the_calendar_never_lists_it() -> None:
    fair = DAYS["bryony_asks_seventeen"]
    birthday = fair + 10
    assert LIB.world().calendar.date_of(birthday).weekday() == 0  # "the Monday after the fair", as she says on day 120
    assert VISIT.kind == "ask" and VISIT.unannounced and fair + (VISIT.due_in_days or 0) < birthday
    world = LIB.world()
    assert "bryony" not in expected_on(new_game(1, world), world, fair)


def test_she_is_the_asker_and_pays_the_terms_her_other_jobs_offer() -> None:
    [pick] = VISIT.picks
    reply = VISIT.on_outcome[pick.outcome]
    gran = next(v for v in LIB.content.visits if v.id == "bryony_keep_gran").on_outcome["bryony_asked"]
    assert (reply.works, reply.asker, reply.meets) == ("bryony", "bryony", "request")
    assert reply.terms == gran.terms


@pytest.mark.parametrize(("aim", "said"), [("terms:rarity", "bryony_seventeen_sundew"),
                                           ("terms:nothing", "bryony_seventeen_nothing")])
def test_kept_she_answers_her_terms_on_day_120(aim: str, said: str) -> None:
    done = run(aim)
    results = dict(done.state.results)
    assert done.failures == () and band(done.state, "bryony") == "close"
    assert results["bryony_asks_seventeen"] == "bryony_kept" and ("bryony", "bryony") in done.state.asked
    assert [b for b in LATER if b in results] == [said]


def test_her_ring_hangs_a_year_from_the_night_it_is_threaded() -> None:
    done = run("terms:nothing")
    [ring] = [h for h in done.state.wall if h.ring == "bryony"]
    night = max(d for d, kind in done.state.workings if kind == "keeping")
    world = LIB.world()
    threaded = world.calendar.date_of(night)
    assert world.calendar.date_of(ring.due or 0) == threaded.replace(year=threaded.year + 1)


@pytest.mark.parametrize(("aim", "said"), [("declined", "echo_bryony_asks_seventeen"), ("left", "bryony_eighteen_anyway")])
def test_not_kept_she_says_so_on_day_120(aim: str, said: str) -> None:
    done = run(aim)
    results = dict(done.state.results)
    assert done.failures == () and results["bryony_asks_seventeen"] == aim
    assert all(h.ring != "bryony" for h in done.state.wall)
    assert [b for b in LATER if b in results] == [said]


def test_spread_thin_reads_her_keeping() -> None:
    scene = next(s for s in LIB.content.scenes if s.id == "spread_bryony_unchanged")
    assert scene.when is not None and any(c.beat == "bryony_asks_seventeen" and c.states == ("bryony_kept",)
                                          for c in scene.when.conditions)
    assert DAYS["spread_bryony_unchanged"] == DAYS["spread_bryony"]
