"""The simulator's branch check: every gated beat in the shipped content comes in a run steered to each state its `when`
names (a band, for a `when` on a patron's trust); an ask's every ending and each band can be steered to, and a branch
nothing can reach goes red."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, PlayedDay, Scene, Slot, When, close_scenes, read_when
from gotobeds_app.sim import check_branches
from gotobeds_app.sim.branches import gated
from gotobeds_app.sim.branches.check import aims, ENDING_UNSTEERED, RIDING_UNSTEERED, SAVE_STATE_UNSTEERED, condition_kind, save_state_beats, unsteered
from gotobeds_app.sim.branches.memories import memory_aims
from gotobeds_app.sim.violation import CHECKED_NIGHTLY, NOT_CHECKED
from gotobeds_app.sim.branches.trust import trust_aims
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


def _after_bryony() -> int:
    """Ten days past Bryony's last beat before the endings, or the day before the ending day if that comes first (after it
    only an ending's own scenes come): late enough for every band and ending of hers, without playing the whole year."""
    content = library().content
    hers = {v.id for v in content.visits if v.villager == "bryony"} | {s.id for s in content.scenes if "bryony" in s.cast}
    last = content.endings.day if content.endings is not None else None
    after = max(d.day for d in content.days.played for beats in d.beats.values()
                if hers & set(beats) and (last is None or d.day < last)) + 10
    return after if last is None else min(after, last - 1)


@pytest.mark.parametrize("state", ["gran_kept", "none", "left"])
def test_each_ending_of_an_ask_can_be_steered_to(state: str):
    after = _after_bryony()
    scene = Scene("after_gran", (), ("gran_ring_tied",), "draft", When("bryony_keep_gran", (state,)))
    branches = check_branches(_with_scene(library(), scene, after), frozenset({"after_gran"}), checked=False)
    assert [(br.state, br.came, br.failures) for br in branches] == [(state, True, ())]


def test_a_branch_waiting_on_a_later_beat_goes_red():
    walk = next(d.day for d in library().content.days.played if any("walk_to_third_post" in b for b in d.beats.values()))
    scene = Scene("too_early", (), ("gran_ring_tied",), "draft", When("walk_to_third_post", ("seen",)))
    lib = _with_scene(library(), scene, walk - 1)
    assert ("too_early", walk - 1, scene.when) in gated(lib.world())
    [branch] = check_branches(lib, frozenset({"too_early"}))
    assert not branch.came
    assert [f.violation.invariant for f in branch.failures] == [BRANCH_REACHABLE]


PLACED_DAY = 6
"""The first unplayed day after Bryony's first visit, with nothing placed on it: the cheapest steered run a beat waiting on a beat has."""


def _placed(kind: str) -> When:
    """A condition on what the day fixes (`kind`), true on `PLACED_DAY`: placement settles it, so the checker has
    nothing to steer."""
    world, day = library().world(), PLACED_DAY
    if kind == "season":
        return When(None, (world.calendar.facts(day).season or "none",), season="today")
    if kind == "weather":
        return When(None, (world.calendar.facts(day).weather or "none",), weather="today")
    feast = world.calendar.feasts[0].id
    return When(None, ("in",), calendar=feast, within=(-400, 400))


@pytest.mark.parametrize("kind", ["season", "weather", "calendar"])
def test_a_condition_the_day_fixes_is_left_unsteered_beside_a_beat(kind: str):
    placed = _placed(kind)
    scene = Scene("placed_beside", (), ("gran_ring_tied",), "draft", replace(When("bryony_gran_tired", ("bryony_sleep_tea",)), also=(placed,)))
    branches = check_branches(_with_scene(library(), scene, PLACED_DAY), frozenset({"placed_beside"}), checked=False)
    assert [(br.state, br.came, br.failures) for br in branches] == [("bryony_sleep_tea", True, ())]


def test_a_kind_of_condition_the_checker_does_not_know_fails_naming_it():
    with pytest.raises(ValueError, match="years"):
        condition_kind(When(None, ("short",), years="spent"))


@pytest.mark.parametrize("band", ["wary", "even", "close"])
def test_each_band_of_a_patron_can_be_steered_to(band: str):
    after = _after_bryony()
    scene = Scene("bryony_band", ("bryony",), ("bryony_slept",), "draft", When(None, (band,), trust="bryony"))
    [branch] = check_branches(_with_scene(library(), scene, after), frozenset({"bryony_band"}), checked=False)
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


def test_the_chain_of_aims_goes_up_every_beat_a_when_names_not_only_the_first():
    world = library().world()
    chain = dict(aims(world, "wilf_forget", "declined"))
    assert chain["wilf_forget"] == "declined" and chain["lettice_forget"] == "brother_burnt"
    assert chain["agnes_walks_home"] == "seen" and chain["bryony_keep_gran"] == "none"
    called = dict(aims(world, "hob_forget", "declined"))
    assert called["hob_moss"] == "moss_called" and called["lettice_forget"] == "brother_burnt" and called["wat_teaches_calling"] == "wat_teaches"
    told = dict(aims(world, "tom_forget", "declined"))
    assert told["bryony_called_it_off"] == "seen" and told["bryony_tom_cough"] == "bryony_told", "a fate up the chain is steered"


def test_a_forgetting_the_offered_recipes_cannot_pay_for_takes_a_patrons_rarity_first():
    """A lost wish burns one herb more than the recipes the herb bed makes sure of by then: the run takes Wat's horse
    chestnuts, on his last visit before the ask, and Lettice's spirits for the chestnut bottle, since an afternoon the
    cart comes may pass before the forgetting is owed."""
    lib = library()
    world = lib.world()
    def cond(beat: str, state: str) -> When:
        return next(c for s in world.content.scenes if s.id == beat and s.when for c in s.when.conditions if state in c.states)
    found = {s: memory_aims(lib, world, cond(b, s), s, d) for b, s, d in (
        ("wilf_forgot_kept", "wilf_eel_kept", 89), ("wilf_forgot_lost", "wilf_eel_lost", 89),
        ("tom_forgot_kept", "tom_summer_kept", 215), ("tom_forgot_lost", "tom_summer_lost", 215),
        ("hob_forgot_kept", "hob_pup_kept", 276), ("hob_forgot_lost", "hob_pup_lost", 276))}
    spirits = ("lettice_forget", "terms:rarity")
    assert {s: a for s, a in found.items() if a} == {"wilf_eel_lost": (("wat_sedge_rings", "terms:rarity"), spirits),
                                                    "tom_summer_lost": (("wat_kit_grow", "terms:rarity"), spirits),
                                                    "hob_pup_lost": (("wat_kit_grow", "terms:rarity"), spirits)}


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
