"""The simulator's branch check: every gated beat in the shipped content comes in a run steered to each state its `when`
names (a band, for a `when` on a patron's trust); an ask's every ending and each band can be steered to, and a branch
nothing can reach goes red."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, PlayedDay, Scene, Slot, When
from gotobeds_app.sim import check_branches
from gotobeds_app.sim.branches import gated
from gotobeds_app.sim.branches.check import ASSESSOR_UNSTEERED, ENDING_UNSTEERED, FIGURE_UNSTEERED
from gotobeds_app.sim.violation import NOT_CHECKED
from gotobeds_app.sim.branches.trust import trust_aims
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library


def _riders() -> set[str]:
    """The Assessor's scenes ride along with his visits, and the reports of Ebba's post along any played day, instead of
    being placed; the branch check names both not checked."""
    law, figure = library().content.assessor, library().content.figure
    out: set[str] = set() if law is None else {*(s.scene for s in law.stages), *((law.warning,) if law.warning else ())}
    return out | (set() if figure is None else {*(r.scene for r in figure.reports), figure.at_step})


def _on_ending() -> set[str]:
    """Beats waiting on an ending: no run is steered toward one, so the branch check names them not checked."""
    return {s.id for s in library().content.scenes if s.when is not None and any(c.ending for c in s.when.conditions)}


def _named() -> set[tuple[str, str]]:
    beats = (*library().content.scenes, *library().content.visits)
    return {(b.id, x) for b in beats if b.when is not None and b.id not in _riders() | _on_ending()
            for c in b.when.conditions for x in c.states}


GATED = sorted({beat for beat, _, _ in gated(library().world())})


def test_every_shipped_when_is_on_a_placed_beat():
    assert GATED and set(GATED) == {beat for beat, _ in _named()} | _on_ending()


def test_the_beats_on_an_ending_are_named_not_checked():
    assert _on_ending()
    assert check_branches(library(), frozenset(_on_ending())) == ()
    assert ENDING_UNSTEERED in NOT_CHECKED


def test_the_assessor_scenes_are_named_not_checked():
    assert _riders()
    check_branches(library(), frozenset())
    assert ASSESSOR_UNSTEERED in NOT_CHECKED and FIGURE_UNSTEERED in NOT_CHECKED
    assert any(s.when is not None and s.when.trust is not None for s in library().content.scenes), "no trust when shipped"


ECHO = "echo_bryony_tom_cough"
"""The one decline steered per PR, the cheapest: the loader already proves each offer has its echo
(`check_echoes`), and the nightly simulator steers every `"declined"` branch (`sim/main.py`, `check_branches`)."""


def _per_pr() -> list[tuple[str, str]]:
    return sorted((b, x) for b, x in _named() if x != "declined" or b == ECHO)


def test_the_per_pr_sweep_keeps_one_decline():
    assert [b for b, x in _per_pr() if x == "declined"] == [ECHO]
    assert sum(x == "declined" for _, x in _named()) > 1


@pytest.mark.parametrize(("beat", "state"), _per_pr())
def test_every_shipped_branch_comes_with_nothing_broken(beat: str, state: str):
    branches = check_branches(library(), frozenset({beat}), frozenset({state}))
    assert [(br.beat, br.state, br.came, br.failures) for br in branches] == [(beat, state, True, ())]


def _with_scene(lib: Library, scene: Scene, day: int) -> Library:
    content = lib.content
    played = PlayedDay(day, {Slot.MORNING: (scene.id,), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")
    days = Days(tuple(sorted((*content.days.played, played), key=lambda d: d.day)), content.days.unplaced)
    return replace(lib, content=replace(content, scenes=(*content.scenes, scene), days=days))


def _after_bryony() -> int:
    """Ten days past Bryony's last beat: late enough for every band and ending of hers, without playing the whole year."""
    content = library().content
    hers = {v.id for v in content.visits if v.villager == "bryony"} | {s.id for s in content.scenes if "bryony" in s.cast}
    return max(d.day for d in content.days.played for beats in d.beats.values() if hers & set(beats)) + 10


@pytest.mark.parametrize("state", ["gran_kept", "none", "left"])
def test_each_ending_of_an_ask_can_be_steered_to(state: str):
    after = _after_bryony()
    scene = Scene("after_gran", (), ("gran_ring_tied",), "draft", When("bryony_keep_gran", (state,)))
    branches = check_branches(_with_scene(library(), scene, after), frozenset({"after_gran"}))
    assert [(br.state, br.came, br.failures) for br in branches] == [(state, True, ())]


def test_a_branch_waiting_on_a_later_beat_goes_red():
    walk = next(d.day for d in library().content.days.played if any("walk_to_third_post" in b for b in d.beats.values()))
    scene = Scene("too_early", (), ("gran_ring_tied",), "draft", When("walk_to_third_post", ("seen",)))
    lib = _with_scene(library(), scene, walk - 1)
    assert ("too_early", walk - 1, scene.when) in gated(lib.world())
    [branch] = check_branches(lib, frozenset({"too_early"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]


@pytest.mark.parametrize("band", ["wary", "even", "close"])
def test_each_band_of_a_patron_can_be_steered_to(band: str):
    after = _after_bryony()
    scene = Scene("bryony_band", ("bryony",), ("bryony_slept",), "draft", When(None, (band,), trust="bryony"))
    [branch] = check_branches(_with_scene(library(), scene, after), frozenset({"bryony_band"}))
    assert (branch.state, branch.came, branch.failures) == (band, True, ())


def test_a_band_out_of_reach_by_its_day_goes_red():
    scene = Scene("too_soon_wary", ("bryony",), ("bryony_slept",), "draft", When(None, ("wary",), trust="bryony"))
    [branch] = check_branches(_with_scene(library(), scene, 3), frozenset({"too_soon_wary"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]
    assert "bryony's trust wary" in branch.failures[0].violation.detail


def test_a_close_run_serves_each_earlier_visit_for_the_most_trust_and_a_wary_one_leaves_a_promise_to_lapse():
    world = library().world()
    gate = "bryony"
    assert trust_aims(world, gate, "close", 7) == (("bryony_gran_tired", "bryony_sleep_tea"), ("bryony_tom_cough", "bryony_told"))
    assert trust_aims(world, gate, "wary", 7) == (("bryony_gran_tired", "owed"), ("bryony_tom_cough", "none"))
    assert trust_aims(world, gate, "even", 3) == (("bryony_gran_tired", "none"),)


def test_a_band_of_the_marsh_s_hold_comes_where_the_run_reaches_it_and_goes_red_where_it_cannot():
    """Kit's ring hangs from Wat's first visit on day 10, so the spread is near from then and no keeping can make it
    wide by day 17."""
    near = Scene("spread_near", (), ("gran_ring_tied",), "draft", When(None, ("near",), hold="spread"))
    [came] = check_branches(_with_scene(library(), near, 17), frozenset({"spread_near"}))
    assert (came.state, came.came, came.failures) == ("near", True, ())
    wide = Scene("spread_wide", (), ("gran_ring_tied",), "draft", When(None, ("wide",), hold="spread"))
    [branch] = check_branches(_with_scene(library(), wide, 17), frozenset({"spread_wide"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]
    assert "the marsh's spread wide" in branch.failures[0].violation.detail
