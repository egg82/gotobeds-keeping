"""The shipped endings: a save that never opens the back room reaches The shop the day after Martinmas, its scenes come in
order, coloured by the promises kept at the counter; the ending stays fixed whatever is done after; Abner's last offers,
turned down, are echoed that morning; and the simulator's ending check goes red on a moved ending or a broken rule."""
from dataclasses import replace
from functools import cache

from gotobeds_app.content import load_content
from gotobeds_app.engine import (Decline, EndSlot, Name, Next, Reached, State, World, apply, counter, ending, fix,
                                 new_game)
from gotobeds_app.sim.story.endings import broken_rule, check_ending
from tests.ending_contract.build import on, world

KEPT = ("bryony_gran_tired", "bryony_sleep_tea")
"""A promise kept at the counter."""


@cache
def _world() -> World:
    return load_content().world()


def _walk(decline: frozenset[str] = frozenset()) -> State:
    """A save that never works a night, declining the offers in `decline` and letting every other visitor go, at the
    ending day's first beat."""
    w = _world()
    assert w.content.endings is not None
    state = apply(new_game(1, w), Name("Ann", "she"), w)
    while state.day < w.content.endings.day:
        beat = counter(state, w)
        state = apply(state, EndSlot() if beat is None else Decline(beat) if beat in decline else Next(), w)
    return state


@cache
def _martinmas() -> State:
    return _walk()


def _beats(state: State) -> list[str]:
    w, out = _world(), list[str]()
    while (beat := counter(state, w)) is not None and len(out) < 20:
        out.append(beat)
        state = apply(state, Next(), w)
    return out


def _unfixed(state: State) -> State:
    """`state` with its fixed ending dropped and recomputed from the save: the morning the ending was reached."""
    return fix(replace(state, ending=None), _world())


def test_a_save_that_never_works_a_night_reaches_the_shop_the_day_after_martinmas():
    state = _martinmas()
    assert not state.workings and (state.day, state.beat) == (284, 0)
    assert state.ending == Reached("the_shop", "shop", "few", None, ("bryony",)), "fixed by the command that reached it"
    assert _beats(state) == ["shop_last_morning", "shop_few", "shop_new_label"]


def test_the_more_promises_kept_the_fuller_the_last_morning():
    state = _martinmas()
    assert _beats(_unfixed(replace(state, results=(*state.results, *(KEPT,) * 6))))[1] == "shop_some"
    assert _beats(_unfixed(replace(state, results=(*state.results, *(KEPT,) * 12))))[1] == "shop_many"


def test_wat_comes_to_the_window_when_kit_went_to_saltcote():
    state = _martinmas()
    beats = _beats(replace(state, results=(*state.results, ("wat_kit_cough", "kit_to_saltcote"))))
    assert beats == ["shop_last_morning", "shop_few", "shop_kit_saltcote", "shop_new_label"]


def test_a_save_that_worked_a_night_never_sees_the_shop():
    assert _beats(_unfixed(replace(_martinmas(), workings=((40, "keeping"),)))) == []


def test_abner_s_last_offer_turned_down_is_echoed_on_the_ending_morning():
    state = _walk(frozenset({"abner_maud_water"}))
    assert ("abner_maud_water", "declined") in state.results
    assert _beats(state) == ["echo_abner_maud_water", "shop_last_morning", "shop_few", "shop_new_label"]


def test_the_ending_stays_fixed_whatever_is_done_after_and_the_unfixed_version_is_caught():
    w, state = _world(), _martinmas()
    worked = replace(state, day=state.day + 3, workings=((285, "keeping"),) * 6, slept=(286, 287, 288))
    assert ending(worked, w) == state.ending, "a working after the ending day changes nothing shown"
    assert check_ending(state, worked, w) == []
    unfrozen = replace(worked, ending=None)
    assert [v.detail for v in check_ending(state, unfrozen, w)] == [
        "the ending moved from the_shop:few to spread_thin:years after it was reached"]


def test_the_simulator_s_ending_check_goes_red_on_a_broken_rule():
    w = world()
    worked = on(trust={"a": 4}, finished={"a": 1})
    assert check_ending(on(day=9), worked, w) == []
    assert broken_rule(worked, w, Reached("shop", "shop", "few")) == "shop reached with 1 workings done"
    assert broken_rule(worked, w, Reached("thin", "spread_thin", "light")) == "thin reached with a way finished"
    assert broken_rule(on(), w, Reached("a_own", "patron", "light", "b")) == "a_own reached with none of its patrons' ways finished"
    assert broken_rule(worked, w, Reached("a_own", "patron", "light", "a")) == "a_own has its own patron a at the door"
    assert broken_rule(on(trust={"a": 4, "b": 3}, finished={"a": 1}), w, Reached("ab_mix", "mix", "light")) == \
        "ab_mix reached without the ways its row requires"
    assert broken_rule(on(trust={"a": 4}, finished={"a": 1, "b": 1}), w, Reached("ab_mix", "mix", "light")) == \
        "ab_mix reached with a patron's trust at 0 or below"
