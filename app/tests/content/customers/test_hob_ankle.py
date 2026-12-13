"""Hob's sprain after the day-149 knot is an ankle (#1093): the ankle visits come once the knot is anything but unmet, the
wrist visits only while it is, so exactly one of each pair can be drawn in every state the knot can stand in."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine import Serve, new_game
from gotobeds_app.engine.content.model_grimoire import Concluded
from gotobeds_app.engine.counter.customers import holding, off_on
from gotobeds_app.services import shipped
from gotobeds_app.sim import play

LIB = shipped()
POOL = LIB.content.customers
assert POOL is not None
BY_ID = LIB.world().content.visit_by_id
LINES = {line.id: line for line in LIB.content.lines}
GRIMOIRE = {e.id: e for e in LIB.content.grimoire.entries}
SEASONS = {"green": 160, "harvest": 200}
STATES = sorted(beat_states(LIB.content, {}, {}, "hob_knot"))


def _drawn(lib: Library, season: str, state_of_knot: str) -> set[str]:
    world = lib.world()
    day = SEASONS[season]
    results = () if state_of_knot == "unmet" else (("hob_knot", state_of_knot),)
    state = replace(new_game(1, world), day=day, results=results)
    off = off_on(world, day, holding(state, world))
    return {f"hob_ache_sprain{x}_{season}" for x in ("", "_ankle")} - off


@pytest.mark.parametrize("season", SEASONS)
@pytest.mark.parametrize("knot", STATES)
def test_exactly_one_of_the_wrist_and_ankle_visits_can_be_drawn_in_every_knot_state(season: str, knot: str) -> None:
    wrist, ankle = f"hob_ache_sprain_{season}", f"hob_ache_sprain_ankle_{season}"
    assert _drawn(LIB, season, knot) == ({wrist} if knot == "unmet" else {ankle})


def test_the_states_checked_are_every_one_the_knot_can_stand_in() -> None:
    assert {"unmet", "hob_sprain_tied", "hob_sprain_loose", "left"} <= set(STATES)


def test_the_check_can_fail_with_the_ankle_when_taken_off_both_come_after_the_knot() -> None:
    assert POOL is not None
    planted = replace(LIB, content=replace(LIB.content, customers=replace(POOL, pool=tuple(
        replace(c, when=None) if c.visit == "hob_ache_sprain_ankle_green" else c for c in POOL.pool))))
    assert _drawn(planted, "green", "unmet") == {"hob_ache_sprain_green", "hob_ache_sprain_ankle_green"}


@pytest.mark.parametrize("season", SEASONS)
def test_an_ankle_visit_keeps_the_wrists_case_and_clues_and_names_no_wrist_or_churn(season: str) -> None:
    wrist, ankle = BY_ID[f"hob_ache_sprain_{season}"], BY_ID[f"hob_ache_sprain_ankle_{season}"]
    assert ankle.case == wrist.case and len(ankle.request) == len(wrist.request)
    assert {k: (r.meets) for k, r in ankle.on_outcome.items()} == {k: r.meets for k, r in wrist.on_outcome.items()}
    for ask, was in zip(ankle.request, wrist.request):
        assert {(p.kind, p.id) for s in LINES[ask].spans for p in s.points_at} == {
            (p.kind, p.id) for s in LINES[was].spans for p in s.points_at}
    said = " ".join(LINES[x].text for x in (*ankle.request, *ankle.again, *ankle.again_signs,
                                            *(r.line for r in ankle.on_outcome.values()))).lower()
    assert "ankle" in said and "wrist" not in said and "churn" not in said


@pytest.mark.parametrize("season", SEASONS)
def test_each_ankle_visit_has_its_own_learned_case_record_keyed_by_its_visit(season: str) -> None:
    entry = GRIMOIRE[f"case_hob_ache_sprain_ankle_{season}"]
    learned = entry.learned
    assert isinstance(learned, Concluded) and learned.visit == f"hob_ache_sprain_ankle_{season}"
    assert "ankle" in entry.text and "wrist" not in entry.text
    assert {k for k, _ in entry.went} == set(BY_ID[learned.visit].on_outcome)


def test_a_played_seed_that_ties_the_knot_plays_the_ankle_sprain_after_it_and_never_the_wrist_one() -> None:
    run = play(LIB, 2, "diligent", 190, checked=False)
    served = [c.visit for c in run.log if isinstance(c, Serve) and c.visit.startswith("hob_ache_sprain_")]
    assert dict(run.state.results)["hob_knot"] == "hob_sprain_tied"
    assert "hob_ache_sprain_ankle_green" in served
    assert not {"hob_ache_sprain_green", "hob_ache_sprain_harvest"} & set(served)
