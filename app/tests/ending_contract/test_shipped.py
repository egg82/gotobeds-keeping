"""The shipped endings: a save that never opens the back room reaches The shop on Martinmas, and its scenes come in order,
coloured by the promises kept at the counter; the simulator's ending check goes red on a broken rule."""
from dataclasses import replace
from functools import cache

from gotobeds_app.content import load_content
from gotobeds_app.engine import EndSlot, Name, Next, Reached, State, World, apply, counter, ending, new_game
from gotobeds_app.sim.story.endings import broken_rule, check_ending
from tests.ending_contract.build import on, world

KEPT = ("bryony_gran_tired", "bryony_sleep_tea")
"""A promise kept at the counter."""


@cache
def _world() -> World:
    return load_content().world()


@cache
def _martinmas() -> State:
    """A save that lets every visitor go and never works a night, at the ending day's first beat."""
    w = _world()
    assert w.content.endings is not None
    state = apply(new_game(1, w), Name("Ann", "she"), w)
    while state.day < w.content.endings.day:
        state = apply(state, Next() if counter(state, w) is not None else EndSlot(), w)
    return state


def _beats(state: State) -> list[str]:
    w, out = _world(), list[str]()
    while (beat := counter(state, w)) is not None and len(out) < 20:
        out.append(beat)
        state = apply(state, Next(), w)
    return out


def test_a_save_that_never_works_a_night_reaches_the_shop_on_martinmas():
    state = _martinmas()
    assert not state.workings and (state.day, state.beat) == (283, 0)
    reached = ending(state, _world())
    assert reached is not None and (reached.id, reached.colouring, reached.door) == ("the_shop", "few", None)
    assert _beats(state) == ["shop_last_morning", "shop_few", "shop_new_label"]


def test_the_more_promises_kept_the_fuller_the_last_morning():
    state = _martinmas()
    assert _beats(replace(state, results=(*state.results, *(KEPT,) * 6)))[1] == "shop_some"
    assert _beats(replace(state, results=(*state.results, *(KEPT,) * 12)))[1] == "shop_many"


def test_wat_comes_to_the_window_when_kit_went_to_saltcote():
    state = _martinmas()
    beats = _beats(replace(state, results=(*state.results, ("wat_kit_cough", "kit_to_saltcote"))))
    assert beats == ["shop_last_morning", "shop_few", "shop_kit_saltcote", "shop_new_label"]


def test_a_save_that_worked_a_night_never_sees_the_shop():
    state = _martinmas()
    assert _beats(replace(state, workings=((40, "keeping"),))) == []


def test_the_simulator_s_ending_check_goes_red_on_a_moved_ending_or_a_broken_rule():
    w = world()
    shop, worked = on(workings=()), on(trust={"a": 4}, finished={"a": 1})
    assert check_ending(shop, shop, w) == [] and check_ending(worked, worked, w) == []
    assert [v.detail for v in check_ending(shop, worked, w)] == ["the ending moved from shop to a_own after it was reached"]
    assert broken_rule(worked, w, Reached("shop", "shop", "few")) == "shop reached with 1 workings done"
    assert broken_rule(worked, w, Reached("thin", "spread_thin", "light")) == "thin reached with a way finished"
    assert broken_rule(on(), w, Reached("a_own", "patron", "light", "b")) == "a_own reached with none of its patrons' ways finished"
    assert broken_rule(worked, w, Reached("a_own", "patron", "light", "a")) == "a_own has its own patron a at the door"
