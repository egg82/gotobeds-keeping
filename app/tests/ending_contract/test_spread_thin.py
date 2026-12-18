"""The Spread thin ending in the shipped content: on the ending day Ebba's notes are half-filled; in a last week from Lady
Day each patron whose way was started comes in once more, each fate told by its own result in every version; then on
the first clear morning after it Ebba stands at the first post, and the colouring follows."""
from collections.abc import Callable
from itertools import product
from dataclasses import replace

import pytest

from gotobeds_app.engine import close_scenes, over
from gotobeds_app.engine import RING_STATES, EndSlot, Hung, Next, Reached, Slot, State, apply, counter, hold_band
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.engine.standing.known import write
from tests.ending_contract.shipped_walk import kit_ring, overriding, result_sets, results_of, shipped_world, standing_in, walk

ENDING_DAY, LADY_DAY, WAT, ABNER, LETTICE, CLEAR = 284, 417, 419, 421, 423, 429
"""Thursday 12 November; Thursday 25 March, Lady Day; Saturday 27, Monday 29 and Wednesday 31 March; Tuesday 6 April,
the first clear morning after Lady Day."""
COLOURINGS = ["memories", "sleep", "years", "light"]
STARTED = (("wat_way_order", 10), ("abner_way_nights", 31), ("lettice_way_never", 15))
"""A piece written on each way the walked save leaves unstarted (Bryony's is started on day 7 in every game)."""


def _in(colouring: str = "years", results: tuple[tuple[str, str], ...] = (),
        learned: tuple[tuple[str, int], ...] = STARTED, asked: tuple[tuple[str, str], ...] = (), hung: bool = True) -> State:
    """The walked save with Spread thin fixed on it, coloured so, with Kit's ring hung unless `hung` is False."""
    state = kit_ring(walk(), hung)
    return replace(state, ending=Reached("spread_thin", "spread_thin", colouring),
                   results=overriding(state, results), learned=(*state.learned, *learned), asked=(*state.asked, *asked))


def _seen(state: State, until: int = CLEAR) -> list[tuple[int, Slot, str]]:
    """Every Spread thin beat seen from `state` to the end of day `until`, with its day and slot."""
    w, seen = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until and not over(state, w):
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
            seen.append((state.day, state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return [x for x in seen if x[2].startswith("spread_")]


def _on(state: State, day: int) -> list[str]:
    return [b for d, _, b in _seen(state, day) if d == day]


def test_the_notes_on_the_ending_day_then_a_patron_a_visit_through_the_last_week_then_ebba():
    days = [(d, s) for d, s, _ in _seen(_in())]
    assert sorted(set(days)) == [(d, Slot.MORNING) for d in (ENDING_DAY, LADY_DAY, WAT, ABNER, LETTICE, CLEAR)]
    assert _on(_in(), LADY_DAY) == ["spread_bryony", "spread_bryony_married", "spread_bryony_route"]
    assert _on(_in(), WAT) == ["spread_wat", "spread_kit_kept", "spread_sedge_none", "spread_wat_settles"]
    assert _on(_in(), ABNER) == ["spread_abner", "spread_maud_same"]
    assert _on(_in(), LETTICE) == ["spread_lettice", "spread_lettice_remembers", "spread_boy_walks",
                                   "spread_lettice_walks"]


def test_kit_is_still_nine_where_wat_never_asked_after_his_cough():
    assert "spread_kit_kept" in _on(_in(results=(("wat_kit_cough", "unmet"),)), WAT)


def test_maud_s_water_is_asked_wherever_her_years_stand_as_her_unchanged_fate_needs_so_it_is_never_unmet_there():
    """Why Spread thin has no Maud line for the water never asked: the proof in #1089 rests on this `when`."""
    water = next(v for v in shipped_world().content.visits if v.id == "abner_maud_water")
    scenes = {s.id: s for s in shipped_world().content.scenes}
    for scene in ("spread_maud_same", "spread_maud_yesterday"):
        when = scenes[scene].when
        assert when is not None
        assert water.when in when.conditions, scene


@pytest.mark.parametrize(("results", "learned", "told"), [
    ((("abner_maud_yesterday", "maud_yesterday"),), STARTED[::2], ["spread_maud_yesterday"]),
    ((), STARTED, ["spread_abner", "spread_maud_same"])])
def test_where_maud_remembers_yesterday_the_released_gate_is_told_and_abner_comes_in_once_either_way(
        results: tuple[tuple[str, str], ...], learned: tuple[tuple[str, int], ...], told: list[str]):
    on_day = _on(_in(results=results, learned=learned), ABNER)
    assert on_day == told
    scenes = shipped_world().content.scene_by_id
    assert [ln for b in on_day for ln in scenes[b].lines].count("spread_abner_in") == 1


def test_only_a_patron_whose_way_was_started_comes_in():
    alone = {d for d, _, _ in _seen(_in(learned=()))}
    assert alone == {ENDING_DAY, LADY_DAY, LETTICE, CLEAR}
    assert {d for d, _, _ in _seen(_in(learned=STARTED[1:2]))} == {ENDING_DAY, LADY_DAY, ABNER, LETTICE, CLEAR}


def test_the_ending_day_reads_the_kept_rings_and_the_stuck_chalk_from_the_marsh_s_hold():
    w, state = shipped_world(), _in()
    on_day = _on(state, ENDING_DAY)
    assert on_day[:2] == ["spread_herald", "spread_notes"]
    assert ("spread_kept" in on_day) is (hold_band(state, w, "spread") != "none")
    assert "spread_stuck" not in on_day and hold_band(state, w, "longest_stuck") in ("moving", "one")


def test_the_stuck_chalk_reads_the_year_s_longest_run_long_after_the_mark_moved_on():
    w, state = shipped_world(), _in()
    march = replace(state, workings=(*state.workings, *((d, "keeping") for d in (42, 43, 44, 49, 50, 51))))
    assert (hold_band(march, w, "stuck"), hold_band(march, w, "longest_stuck")) == ("moving", "two")
    assert "spread_stuck" in _on(march, ENDING_DAY)


@pytest.mark.parametrize(("colouring", "first", "after"), [("memories", [], ["spread_memories"]),
                                                           ("sleep", ["spread_sleep"], []),
                                                           ("years", [], ["spread_years"]),
                                                           ("light", [], ["spread_light"])])
def test_ebba_stands_at_the_first_post_on_the_clear_morning_and_the_cost_colours_it(
        colouring: str, first: list[str], after: list[str]):
    closing = [] if colouring == "light" else ["spread_close"]
    assert _on(_in(colouring), CLEAR) == [*first, "spread_clear", *after, *closing]


def _one_each(clauses: list[str], combos: list[dict[str, str]], fate: Callable[[dict[str, str]], str], hung: bool = True) -> None:
    """For every set of results in `combos`, of `clauses` exactly the one `fate` names shows, and each shows for some.
    The grimoire entries those results make true are written, as they would be in play."""
    w = shipped_world()
    assert {fate(c) for c in combos} == set(clauses), clauses
    for results in combos:
        state = write(_in(results=tuple((k, v) for k, v in results.items() if v != "unmet"), hung=hung), w)
        assert [c for c in clauses if comes(state, w, c)] == [fate(results)], results


def _wedding(r: dict[str, str]) -> str:
    """Said no herself, to Tom or to Gran first, at either visit, else the wedding Tom's cough put off, else married."""
    if {"bryony_told", "bryony_told_again", "bryony_to_gran", "bryony_to_gran_again"} & set(r.values()):
        return "spread_bryony_free"
    if r["bryony_tom_cough"] == "tom_cough":
        return "spread_bryony_wed"
    return "spread_bryony_wed_late" if r["bryony_tom_again"] == "tom_cough_again" else "spread_bryony_married"


def test_exactly_one_wedding_clause_for_every_result_bryony_s_second_visit_and_its_second_chance_can_leave():
    said = {"bryony_told": "bryony_called_it_off", "bryony_told_again": "bryony_called_it_off_late",
            "bryony_to_gran": "bryony_called_it_off", "bryony_to_gran_again": "bryony_called_it_off_late"}
    combos = [{**r, **{said[x]: "seen" for x in r.values() if x in said}}
              for r in result_sets("bryony_tom_cough", "bryony_tom_again")]
    _one_each(["spread_bryony_wed", "spread_bryony_married", "spread_bryony_free", "spread_bryony_wed_late"], combos,
              _wedding)


@pytest.mark.parametrize(("asked", "clause"), [((), "spread_bryony_route"), ((("gran", "bryony"),), "spread_bryony_tied")])
def test_bryony_says_whether_she_could_still_walk_the_route_by_whether_she_ever_asked(
        asked: tuple[tuple[str, str], ...], clause: str):
    route = [b for b in _on(_in(asked=asked), LADY_DAY) if b in ("spread_bryony_route", "spread_bryony_tied")]
    assert route == [clause]


def _kit(r: dict[str, str], hung: bool = True) -> str:
    if r["wat_kit_grow"] == "kit_grows":
        return "spread_kit_grows"
    return {"kit_to_saltcote": "spread_kit_saltcote", "wat_easy_end": "spread_kit_easy", "wat_awake_end": "spread_kit_easy"}.get(
        r["wat_kit_cough"], "spread_kit_kept" if hung else "spread_kit_gave")


@pytest.mark.parametrize("hung", [True, False])
def test_exactly_one_clause_for_kit_for_every_result_wat_s_last_two_visits_can_leave(hung: bool):
    _one_each(["spread_kit_grows", "spread_kit_saltcote", "spread_kit_easy", "spread_kit_kept" if hung else "spread_kit_gave"],
              result_sets("wat_kit_grow", "wat_kit_cough"), lambda r: _kit(r, hung), hung)


SEDGE = ("sedge_ferry", "sedge_alms", "sedge_girl")
OLD_NAMES = {"fag": "wrong", "f": "ferry", "g": "girl"}
"""Three of the scenes keep the ids they had when the lines named the rings that lapsed (a checkpoint can hold a beat id),
the rest are named by the letters of the rings still hanging: f the ferryman's, a the almswoman's, g the miller's girl's."""


def _sedge(rings: dict[str, str]) -> str:
    """Wat's line on Mother Sedge's keepings: each still hanging was renewed in Coldhythe by someone else (the wall froze
    at the ending, so a ring renewed in year one fell due again), the almswoman's the wrong one; with none hanging his
    trade goes to a woman in Coldhythe."""
    hung = "".join(letter for ring, letter in zip(SEDGE, "fag") if rings[ring] == "hung")
    return "spread_sedge_" + OLD_NAMES.get(hung, hung or "none")


def _with_rings(state: State, rings: dict[str, str]) -> State:
    """`state` with each of Mother Sedge's rings standing as `rings` says: on the wall, or ended so."""
    wall = tuple(h for h in state.wall if h.ring not in SEDGE)
    released = tuple(r for r in state.released if r[0] not in SEDGE)
    wall += tuple(Hung(r, 440, ("wat",)) for r, how in rings.items() if how == "hung")
    released += tuple((r, how) for r, how in rings.items() if how not in ("hung", "unhung"))
    return replace(state, wall=wall, released=released)


def test_mother_sedge_s_renewed_keepings_are_named_after_kit_and_a_ring_given_way_is_never_said_renewed():
    hung = _with_rings(_in(), {"sedge_ferry": "hung", "sedge_alms": "hung", "sedge_girl": "lapsed"})
    assert _on(hung, WAT) == ["spread_wat", "spread_kit_kept", "spread_sedge_fa", "spread_wat_settles"]


def test_exactly_one_line_on_mother_sedge_s_keepings_for_every_way_her_rings_can_stand():
    w, clauses = shipped_world(), [f"spread_sedge_{s}" for s in ("wrong", "fa", "ag", "a", "fg", "ferry", "girl", "none")]
    combos = [dict[str, str](zip(SEDGE, c)) for c in product(RING_STATES, repeat=3)]
    assert {_sedge(c) for c in combos} == set(clauses)
    for rings in combos:
        assert [c for c in clauses if comes(_with_rings(_in(), rings), w, c)] == [_sedge(rings)], rings


def _maud(r: dict[str, str]) -> str:
    if r["abner_maud_changing"] == "maud_changing":
        return "spread_maud_changing"
    if r["abner_maud_water"] in ("abner_let_go", "abner_gate_goodbye"):
        return "spread_maud_water" if r["abner_maud_water"] == "abner_let_go" else "spread_maud_gate"
    grey = standing_in(r, "abner_maud_years") in ("maud_grey_hair", "maud_grey_warned")
    if grey:
        return "spread_maud_grey"
    return "spread_maud_yesterday" if r["abner_maud_yesterday"] == "maud_yesterday" else "spread_maud_same"


def test_exactly_one_clause_for_maud_for_every_result_her_last_three_visits_can_leave():
    # Her yesterday released with Abner's way started is never Spread thin: started puts his trust at 4 by his offer's
    # day, the offer comes and finishes the way (#1089, the yesterday route proof). spread_maud_yesterday is pinned on
    # the unstarted way by the arrival test above and the witness in spread/.
    sets = result_sets("abner_maud_yesterday", "abner_maud_years", "abner_years_again", "abner_maud_changing", "abner_maud_water")
    _one_each(["spread_maud_grey", "spread_maud_changing", "spread_maud_same", "spread_maud_water", "spread_maud_gate"],
              [r for r in sets if r["abner_maud_yesterday"] != "maud_yesterday"], _maud)


def test_exactly_one_clause_for_lettice_s_brother_and_one_for_her_boy_for_every_result():
    _one_each(["spread_lettice_forgot", "spread_lettice_remembers"],
              [{"lettice_forget": r} for r in results_of("lettice_forget")],
              lambda r: "spread_lettice_forgot" if r["lettice_forget"] == "brother_burnt" else "spread_lettice_remembers")
    walks = [r for r in results_of("lettice_son_walks") if r not in HELPED]
    _one_each(["spread_boy_walks"], [{"lettice_son_walks": r} for r in walks], lambda r: "spread_boy_walks")


HELPED = {"boy_sleep_tea": "spread_boy_sleeps", "boy_awake": "spread_boy_home", "boy_asked": "spread_boy_asked"}
"""Her boy's results that take her trust to close with her confession, so they come only while her way is unstarted."""


@pytest.mark.parametrize(("result", "clause"), HELPED.items())
def test_her_boy_helped_brings_lettice_in_only_while_her_way_is_unstarted(result: str, clause: str):
    assert _on(_in(results=(("lettice_son_walks", result),), learned=()), LETTICE) == ["spread_lettice_boy", clause, "spread_lettice_boy_remembers"]
    assert not {"spread_lettice_boy", clause} & set(_on(_in(results=(("lettice_son_walks", result),)), LETTICE))
    assert _on(_in(results=(("lettice_son_walks", "boy_myrtle"),), learned=()), LETTICE) == ["spread_lettice_remembers_unstarted"]


@pytest.mark.parametrize("colouring", COLOURINGS)
def test_every_fate_is_told_whatever_was_spent(colouring: str):
    told = _in(colouring, results=(("wat_kit_grow", "kit_grows"), ("abner_maud_water", "abner_let_go"),
                                   ("lettice_forget", "brother_burnt"), ("lettice_son_walks", "boy_myrtle")))
    seen = {b for _, _, b in _seen(told, LETTICE)}
    assert {"spread_kit_grows", "spread_maud_water", "spread_lettice_forgot", "spread_boy_walks_gone"} <= seen


def test_another_ending_shows_none_of_it():
    w = shipped_world()
    ours = {s.id for s in w.content.scenes if s.when is not None and any(c.ending == "spread_thin" for c in s.when.conditions)}
    assert "spread_clear" in ours and not ours & {b for _, _, b in _seen(walk())}


FORGETS = ["brother_burnt", "declined", "none", "left", "owed", "unmet"]
BOY = ["boy_sleep_tea", "boy_awake", "boy_asked", "boy_myrtle", "declined", "none", "left"]
WALKING = ("boy_myrtle", "declined", "none")


def _expected(forget: str, boy: str, started: bool) -> list[str]:
    told = "forgot" if forget == "brother_burnt" else "remembers"
    gone = "_gone" if forget == "brother_burnt" else ""
    if started:
        line = "spread_lettice_forgot" if forget == "brother_burnt" else "spread_lettice_remembers"
        walks = [f"spread_boy_walks{gone}"] if boy in WALKING else []
        return ["spread_lettice", line, *walks, "spread_lettice_walks"]
    if boy in HELPED:
        return ["spread_lettice_boy", f"{HELPED[boy]}{gone if boy == 'boy_asked' else ''}",
                *([f"spread_lettice_boy_{told}"] if told else [])]
    return [f"spread_lettice_{told}_unstarted"] if told else []


@pytest.mark.parametrize("started", [True, False])
@pytest.mark.parametrize("boy", BOY)
@pytest.mark.parametrize("forget", FORGETS)
def test_lettice_tells_her_forgetting_and_her_boy_once_each_in_every_state(forget: str, boy: str, started: bool):
    state = _in(results=(("lettice_forget", forget), ("lettice_son_walks", boy)), learned=STARTED if started else STARTED[:2])
    assert _on(state, LETTICE) == _expected(forget, boy, started)
