"""Bryony's fourth visit and her offer, as shipped (story bible, "Bryony Teale", visit 4 and her last paragraph): kept,
Gran comes to the back step and asks for her own keeping undone, a releasing that meets Bryony's real problem, and at
the fair Bryony says she knows; not kept, Bryony
asks for the cottage kept through the funeral, which ties her, and lets it go the day after. At the May fair she offers
Ebba's way to the sundew while she is close and never asked, or asks to be kept at seventeen while close and asked:
her own keeping, due before her birthday ten days off, which she asks herself (rulings on #91 and #96), paid on her
terms, its ring hung a year from the night it is threaded, and answered when she next comes in, on day 120.
Each run plays the shipped content with the steered simulator player; the invariants of such a run are the sweep's."""
import random
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, TRUST_FOR, Command, EndSlot, Next, Refused, Slot, State, World, apply, band, counter, expected_on, never_asked, new_game,
    night_work, trust,
)
from gotobeds_app.minigames.ring.unthread import check_case
from gotobeds_app.sim import play
from gotobeds_app.sim.players import every_command
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run

LIB = shipped()
FAIR = next(d.day for d in LIB.content.days.played if any("bryony_offers_sundew" in b for b in d.beats.values()))
BEST = (("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"))
"""Bryony's first two visits served for the real problem: her trust reaches the bond before the fair."""


@cache
def run(aims: tuple[Aim, ...]) -> Run:
    return play(LIB, 1, "steered", FAIR + 1, using=steered(aims), checked=False)


def test_gran_asks_for_her_own_keeping_undone_and_it_comes_off_the_wall() -> None:
    done = run((("bryony_keep_gran", "you_asked"),))
    results = dict(done.state.results)
    assert done.failures == () and results["nan_undo_gran"] == "gran_freed"
    assert ("gran", "released") in done.state.released and all(h.ring != "gran" for h in done.state.wall)
    assert "bryony_keep_cottage" not in results and trust(done.state, "nan") == 0
    assert results["bryony_knows_gran_freed"] == "seen"


MIDDLING = (("bryony_gran_tired", "gran_tonic"), ("bryony_tom_cough", "bryony_settled"), ("bryony_friend_awake", "none"),
            ("bryony_tom_again", "none"), ("bryony_keep_gran", "you_asked"))
"""Bryony's first three visits served for no more than she asked, and both her second chances let go: her trust stands
short of the bond before visit 4."""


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
    assert offer in results and not_offered not in results


def test_a_bryony_who_is_not_close_makes_no_offer() -> None:
    done = run((("bryony_gran_tired", "none"), ("bryony_tom_cough", "none"), ("bryony_friend_awake", "none"),
                ("bryony_tom_again", "none"),
                ("bryony_keep_gran", "left")))
    results = dict(done.state.results)
    assert done.failures == () and band(done.state, "bryony") != "close"
    assert "bryony_offers_sundew" not in results and "bryony_asks_seventeen" not in results


def test_grans_release_is_a_sound_case_and_her_visit_is_at_the_back_step() -> None:
    assert check_case(LIB.unthreadings["gran_undone"].case).ok
    visit = next(v for v in LIB.content.visits if v.id == "nan_undo_gran")
    lines = {x.id: x for x in LIB.content.lines}
    assert visit.villager == "nan" and lines[visit.opening[0]].speaker == "shop"
    assert [p.outcome for p in visit.picks] == ["nan_undone"] and visit.on_outcome["nan_undone"].asker is None


DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISIT = next(v for v in LIB.content.visits if v.id == "bryony_asks_seventeen")
CLOSE_AND_ASKED = (("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"),
                   ("bryony_keep_gran", "bryony_asked"))
"""Bryony's first three visits served for her real problem and Gran kept at her own asking: close and asked at the fair."""
LATER = ("echo_bryony_asks_seventeen", "bryony_eighteen_anyway", "bryony_seventeen_broken", "bryony_seventeen_sundew",
         "bryony_seventeen_nothing")


@cache
def seventeen(aim: str) -> Run:
    aims: tuple[Aim, ...] = (*CLOSE_AND_ASKED, ("bryony_asks_seventeen", aim))
    return play(LIB, 1, "steered", DAYS["bryony_seventeen_sundew"] + 1, using=steered(aims), checked=False)


def test_the_fair_asks_before_her_birthday_and_the_calendar_never_lists_it() -> None:
    fair = DAYS["bryony_asks_seventeen"]
    birthday = fair + 10
    assert LIB.world().calendar.date_of(birthday).weekday() == 0  # ten days after the fair, as she says on day 120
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
    done = seventeen(aim)
    results = dict(done.state.results)
    assert done.failures == () and band(done.state, "bryony") == "close"
    assert results["bryony_asks_seventeen"] == "bryony_kept" and ("bryony", "bryony") in done.state.asked
    assert [b for b in LATER if b in results] == [said]


def _accepted(state: State, world: World, chosen: Command) -> State:
    """`chosen` applied, or the first command the engine accepts when it refuses it (the simulator's own fallback)."""
    for command in (chosen, *every_command(state, LIB, world)):
        try:
            return apply(state, command, world)
        except Refused:
            continue
    raise AssertionError("no command is accepted")


@cache
def opened() -> State:
    """The state the moment Bryony's keeping goes on the ledger, its terms taken (nothing): the steered player's
    commands applied in process, without the simulator's checks, which the kept run makes."""
    world, chooser = LIB.world(), steered((*CLOSE_AND_ASKED, ("bryony_asks_seventeen", "terms:nothing")))
    state, rng = new_game(1, world), random.Random(0)
    while state.day <= DAYS["bryony_asks_seventeen"]:
        state = _accepted(state, world, chooser(state, LIB, world, rng))
        if any(o.visit == VISIT.id and not o.asking for o in state.ledger):
            return state
    raise AssertionError("the keeping never went on the ledger")


def test_once_taken_it_is_an_ordinary_offer_due_day_98_with_its_night_shown() -> None:
    state, world = opened(), LIB.world()
    [work] = [w for w in night_work(state, world) if w.visit == VISIT.id]
    assert VISIT.is_offer and (work.due, work.hours, work.ring) == (98, NIGHT_WORK_HOURS, "bryony")


def test_her_ring_hangs_a_year_from_the_night_it_is_threaded() -> None:
    done = seventeen("terms:nothing")
    [ring] = [h for h in done.state.wall if h.ring == "bryony"]
    night = max(d for d, kind in done.state.workings if kind == "keeping")
    world = LIB.world()
    threaded = world.calendar.date_of(night)
    assert world.calendar.date_of(ring.due or 0) == threaded.replace(year=threaded.year + 1)
    assert (ring.due or 0) > max(d.day for d in LIB.content.days.played)  # no played day shows it slacken: no line for it


@pytest.mark.parametrize(("aim", "said"), [("declined", "echo_bryony_asks_seventeen"), ("left", "bryony_eighteen_anyway")])
def test_not_kept_she_says_so_on_day_120(aim: str, said: str) -> None:
    done = seventeen(aim)
    results = dict(done.state.results)
    assert done.failures == () and results["bryony_asks_seventeen"] == aim
    assert all(h.ring != "bryony" for h in done.state.wall)
    assert [b for b in LATER if b in results] == [said]


def broken() -> State:
    """From the keeping just promised, seeded straight on to the night of its due day, day 98, and left undone: the
    lapse at the next dawn, then on to day 120 with every beat there let go."""
    world = LIB.world()
    state = apply(replace(opened(), day=98, slot=Slot.NIGHT, beat=0), EndSlot(), world)
    while state.day < 120:
        state = apply(state, EndSlot(), world)
    while counter(state, world) is not None:
        state = apply(state, Next(), world)
    return state


def test_a_broken_promise_hurts_her_on_day_120_and_costs_her_trust() -> None:
    state = broken()
    results = dict(state.results)
    assert results["bryony_asks_seventeen"] == "none" and all(h.ring != "bryony" for h in state.wall)
    assert [b for b in LATER if b in results] == ["bryony_seventeen_broken"]
    assert trust(state, "bryony") < trust(opened(), "bryony")  # letting her go unanswered moves nothing


def test_spread_thin_reads_her_keeping() -> None:
    scene = next(s for s in LIB.content.scenes if s.id == "spread_bryony_unchanged")
    assert scene.when is not None and any(c.beat == "bryony_asks_seventeen" and c.states == ("bryony_kept",)
                                          for c in scene.when.conditions)
    assert DAYS["spread_bryony_unchanged"] == DAYS["spread_bryony"]
