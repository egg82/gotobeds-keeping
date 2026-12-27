"""Hob's sprain after the day-149 knot is an ankle (#1093): the ankle visits come once the knot is anything but unmet, the
wrist visits only while it is, so exactly one of each pair can be drawn in every state the knot can stand in."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine import new_game
from gotobeds_app.engine.counter.customers import holding, off_on
from gotobeds_app.services import shipped

LIB = shipped()
POOL = LIB.content.customers
assert POOL is not None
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
