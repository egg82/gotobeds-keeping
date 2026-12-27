"""The simulator's branch check: every gated beat in the shipped content comes in a run steered to each state its `when`
names (a band, for a `when` on a patron's trust); an ask's every ending and each band can be steered to, and a branch
nothing can reach goes red."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, PlayedDay, Scene, Slot, When, close_scenes, read_when
from gotobeds_app.sim import check_branches
from gotobeds_app.sim.branches import gated
from gotobeds_app.sim.branches.check import (
    ENDING_UNSTEERED, RIDING_UNSTEERED, SAVE_STATE_UNSTEERED, condition_kind, save_state_beats, unsteered,
)
from gotobeds_app.sim.violation import CHECKED_NIGHTLY, NOT_CHECKED
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library


def _riders() -> set[str]:
    """The Assessor's scenes ride along with his visits, the reports of Ebba's post (and the gauge after them) and the
    riding signs along any played day, instead of being placed; the branch check names all three not checked."""
    law, figure = library().content.assessor, library().content.figure
    out: set[str] = {r.scene for r in library().content.days.riding}
    out |= set() if law is None else {*(s.scene for s in law.stages), *((law.warning,) if law.warning else ())}
    return out | (set() if figure is None else {figure.at_step})


def _on_ending() -> set[str]:
    """Beats waiting on an ending: no run is steered toward one, so the branch check names them not checked."""
    return {s.id for s in library().content.scenes if s.when is not None and any(c.on_ending for c in s.when.conditions)}


def _on_save() -> set[str]:
    """Beats waiting on a morning slept through, a shelf's clue seen, a ring let lapse or a news line said, which no steered
    run aims at."""
    return {s.id for s in library().content.scenes if s.when is not None and s.id not in _riders()
            and any(c.slept or c.made or c.clue or c.ring or c.said for c in s.when.conditions)}


def _named() -> set[tuple[str, str]]:
    beats = (*library().content.scenes, *library().content.visits)
    return {(b.id, x) for b in beats if (w := read_when(library().content, b)) is not None and b.id not in _riders() | _on_ending()
            for c in w.conditions for x in c.states if not unsteered(library().world(), b.id, c, x)}


GATED = sorted({beat for beat, _, _ in gated(library().world())})


def test_every_shipped_when_is_on_a_placed_beat():
    endings = library().content.endings
    at_the_walk: set[str] = set() if endings is None else {s for e in endings.endings for s in e.scenes}
    assert at_the_walk, "the walk's scenes come at its dawn, placed by the ending, not a played day"
    closing = close_scenes(library().content)
    assert closing, "the close comes before each ending's closing, placed by the endings, not a played day"
    assert GATED and set(GATED) == ({beat for beat, _ in _named()} | _on_ending() | _on_save()) - at_the_walk - closing


def test_the_beats_on_an_ending_are_left_to_the_nightly():
    assert _on_ending()
    assert check_branches(library(), frozenset(_on_ending())) == ()
    assert CHECKED_NIGHTLY[ENDING_UNSTEERED] == "per-scene: nightly (--endings)" and ENDING_UNSTEERED not in NOT_CHECKED


def test_a_beat_on_the_save_s_slept_morning_or_clue_is_named_not_checked():
    assert "amos_street_knew_58s" in _on_save()
    check_branches(library(), frozenset({"amos_street_knew_58s"}))
    assert SAVE_STATE_UNSTEERED in NOT_CHECKED


SAVE_STATE_BEATS = ("amos_street_knew_58s", "echo_alms_promise_lapsed", "echo_amos_honey_pot", "echo_sedge_alms_gone",
                    "echo_sedge_ferry_gone", "echo_sedge_ferry_promised", "echo_sedge_girl_gone", "echo_sedge_girl_promised",
                    "echo_sedge_girl_renewed")


def test_the_unsteered_save_state_beats_are_exactly_these_and_named() -> None:
    """A beat whose `when` reads the save joins this set or leaves it only by a change here, beside where it is played."""
    assert save_state_beats(library().world()) == SAVE_STATE_BEATS
    check_branches(library(), frozenset({"amos_street_knew_58s"}))
    assert all(b in NOT_CHECKED[SAVE_STATE_UNSTEERED] for b in SAVE_STATE_BEATS)


def test_the_riding_scenes_are_named_not_checked():
    assert _riders()
    check_branches(library(), frozenset())
    assert RIDING_UNSTEERED in NOT_CHECKED
    assert any(s.when is not None and s.when.trust is not None for s in library().content.scenes), "no trust when shipped"


def _class(beat: str, state: str) -> tuple[str, ...]:
    """Which steering a branch exercises. Every `"declined"` is one class: the loader already proves each offer has its
    echo (`check_echoes`). Any other is the kind of condition steered (`condition_kind`), the patron it hangs on (the
    visitor of the beat it waits on; the patron a trust, asking or terms `when` names; or the marsh), and whether other
    conditions are steered beside it (`check.together`)."""
    content = library().content
    when = next(read_when(content, b) for b in (*content.scenes, *content.visits) if b.id == beat)
    assert when is not None and not any(c.on_ending for c in when.conditions), "a beat on an ending is never steered"
    if state == "declined":
        return ("declined",)
    c = next(c for c in when.conditions if state in c.states)
    visitor = {v.id: v.villager for v in content.visits}
    patron = "marsh" if c.hold else visitor.get(c.beat or "", c.beat) or c.trust or c.asked or c.terms or c.fate or beat
    return (condition_kind(c), patron, "together" if len(when.conditions) > 1 else "alone")


def _per_pr() -> list[tuple[str, str]]:
    """The branches a pull request steers: in each class, the one whose gated beat comes on the earliest day, the
    cheapest run. The nightly simulator steers every branch: `sim/main.py` calls `check_branches(library)` unfiltered
    (`sim_contract/test_shipped.py`'s stand-in takes the library alone, so a filter there goes red), and
    `python -m gotobeds_app.sim --seeds 0` runs that whole sweep locally."""
    day = {beat: d for beat, d, _ in gated(library().world())}
    first: dict[tuple[str, ...], tuple[int, str, str]] = {}
    for beat, state in _named():
        k = _class(beat, state)
        first[k] = min(first.get(k, (day[beat], beat, state)), (day[beat], beat, state))
    return sorted((beat, state) for _, beat, state in first.values())


def test_the_per_pr_sweep_keeps_one_branch_per_class_and_one_decline():
    named, kept = _named(), _per_pr()
    classes = {_class(*b) for b in named}
    assert {_class(*b) for b in kept} == classes and len(kept) == len(classes) < len(named)
    assert sum(x == "declined" for _, x in kept) == 1 < sum(x == "declined" for _, x in named)
    assert {k[0] for k in classes} >= {"declined", "beat", "trust", "asked", "terms", "hold"}


@pytest.mark.parametrize(("beat", "state"), _per_pr())
def test_every_shipped_branch_comes_with_nothing_broken(beat: str, state: str):
    branches = check_branches(library(), frozenset({beat}), frozenset({state}), checked=False)
    when = next(b.when for b in (*library().content.scenes, *library().content.visits) if b.id == beat)
    assert when is not None
    steered = sum(state in c.states for c in when.conditions)
    assert steered
    assert [(br.beat, br.state, br.came, br.failures) for br in branches] == [(beat, state, True, ())] * steered


def _with_scene(lib: Library, scene: Scene, day: int) -> Library:
    content = lib.content
    played = PlayedDay(day, {Slot.MORNING: (scene.id,), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")
    days = Days(tuple(sorted((*content.days.played, played), key=lambda d: d.day)), content.days.unplaced)
    return replace(lib, content=replace(content, scenes=(*content.scenes, scene), days=days))


def test_a_branch_waiting_on_a_later_beat_goes_red():
    walk = next(d.day for d in library().content.days.played if any("walk_to_third_post" in b for b in d.beats.values()))
    scene = Scene("too_early", (), ("gran_ring_tied",), "draft", When("walk_to_third_post", ("seen",)))
    lib = _with_scene(library(), scene, walk - 1)
    assert ("too_early", walk - 1, scene.when) in gated(lib.world())
    [branch] = check_branches(lib, frozenset({"too_early"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]


def test_a_kind_of_condition_the_checker_does_not_know_fails_naming_it():
    with pytest.raises(ValueError, match="years"):
        condition_kind(When(None, ("short",), years="spent"))


def test_a_band_out_of_reach_by_its_day_goes_red():
    scene = Scene("too_soon_wary", ("bryony",), ("bryony_slept",), "draft", When(None, ("wary",), trust="bryony"))
    [branch] = check_branches(_with_scene(library(), scene, 3), frozenset({"too_soon_wary"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]
    assert "bryony's trust wary" in branch.failures[0].violation.detail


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


@pytest.mark.filterwarnings("ignore:This process .* is multi-threaded:DeprecationWarning")  # pytest-timeout's timer thread
def test_branch_runs_played_across_processes_are_the_runs_played_here():
    beats = frozenset({"bryony_slept", "gran_spurns_tonic", "gran_spills_cordial"})
    one, two = (check_branches(library(), beats, jobs=n) for n in (1, 2))
    assert len(one) == 3 and one == two
