"""Bryony's fourth visit and her offer, as shipped (story bible, "Bryony Teale", visit 4 and her last paragraph): kept,
Gran comes to the back step and asks for her own keeping undone, a releasing that meets Bryony's real problem, and at
the fair Bryony says she knows; not kept, Bryony
asks for the cottage kept through the funeral, which ties her, and lets it go the day after. At the May fair she offers
Ebba's way to the sundew while she is close and never asked, or asks to be kept at seventeen while close and asked.
Each run plays the shipped content with the steered simulator player, every invariant checked on the way."""
from functools import cache

import pytest

from gotobeds_app.content import load_content
from gotobeds_app.engine import TRUST_FOR, band, never_asked, trust
from gotobeds_app.minigames.ring.unthread import check_case
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run

LIB = load_content()
FAIR = next(d.day for d in LIB.content.days.played if any("bryony_offers_sundew" in b for b in d.beats.values()))
BEST = (("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"))
"""Bryony's first two visits served for the real problem: her trust reaches the bond before the fair."""


@cache
def run(aims: tuple[Aim, ...]) -> Run:
    return play(LIB, 1, "steered", FAIR + 1, using=steered(aims))


def test_gran_asks_for_her_own_keeping_undone_and_it_comes_off_the_wall() -> None:
    done = run((("bryony_keep_gran", "you_asked"),))
    results = dict(done.state.results)
    assert done.failures == () and results["nan_undo_gran"] == "gran_freed"
    assert ("gran", "released") in done.state.released and all(h.ring != "gran" for h in done.state.wall)
    assert "bryony_keep_cottage" not in results and trust(done.state, "nan") == 0
    assert results["bryony_knows_gran_freed"] == "seen"


MIDDLING = (("bryony_gran_tired", "gran_tonic"), ("bryony_tom_cough", "bryony_settled"), ("bryony_keep_gran", "you_asked"))
"""Bryony's first three visits served for no more than she asked: her trust stands short of the bond before visit 4."""


@pytest.mark.parametrize(("nan", "close"), [("nan_undone", True), ("left", False)])
def test_releasing_gran_is_bryonys_real_problem_met_and_can_carry_her_to_the_offer(nan: str, close: bool) -> None:
    done = run((*MIDDLING, ("nan_undo_gran", nan)))
    results = dict(done.state.results)
    assert done.failures == () and (band(done.state, "bryony") == "close") is close
    assert ("bryony_offers_sundew" in results) is close and ("bryony_knows_gran_freed" in results) is close
    assert trust(done.state, "bryony") == TRUST_FOR["request"] * 2 + (TRUST_FOR["real_problem"] if close else 0)


def test_not_kept_bryony_asks_for_the_cottage_is_tied_and_lets_it_go_after_the_funeral() -> None:
    done = run((("bryony_keep_gran", "left"),))
    results = dict(done.state.results)
    assert done.failures == () and results["bryony_lets_cottage_go"] == "seen"
    assert ("cottage", "bryony") in done.state.asked and not never_asked(done.state, "bryony")
    assert ("cottage", "let_go") in done.state.released and "nan_undo_gran" not in results


@pytest.mark.parametrize(("gran", "offer", "not_offered"), [
    ("you_asked", "bryony_offers_sundew", "bryony_asks_seventeen"),
    ("bryony_asked", "bryony_asks_seventeen", "bryony_offers_sundew"),
])
def test_a_close_bryony_offers_by_whether_she_ever_asked(gran: str, offer: str, not_offered: str) -> None:
    done = run((*BEST, ("bryony_keep_gran", gran)))
    results = dict(done.state.results)
    assert done.failures == () and band(done.state, "bryony") == "close"
    assert results.get(offer) == "seen" and not_offered not in results


def test_a_bryony_who_is_not_close_makes_no_offer() -> None:
    done = run((("bryony_gran_tired", "none"), ("bryony_tom_cough", "none"), ("bryony_keep_gran", "left")))
    results = dict(done.state.results)
    assert done.failures == () and band(done.state, "bryony") != "close"
    assert "bryony_offers_sundew" not in results and "bryony_asks_seventeen" not in results


def test_grans_release_is_a_sound_case_and_her_visit_is_at_the_back_step() -> None:
    assert check_case(LIB.unthreadings["gran_undone"].case).ok
    visit = next(v for v in LIB.content.visits if v.id == "nan_undo_gran")
    lines = {x.id: x for x in LIB.content.lines}
    assert visit.villager == "nan" and lines[visit.opening[0]].speaker == "shop"
    assert [p.outcome for p in visit.picks] == ["nan_undone"] and visit.on_outcome["nan_undone"].asker is None
