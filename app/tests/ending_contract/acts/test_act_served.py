"""The card before an ending's act is served with the act's words on the line after it, and nothing the player does at the
card moves them: a reload serves the same view from the same state and the page draws it at the place it kept, so the
button is the same."""
from dataclasses import replace

from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine import EndSlot, Next, Reached, State, apply, counter
from tests.ending_contract.shipped_walk import shipped_world, walk


def at_scene(ending: str, scene: str) -> State:
    """The walked save with `ending` fixed on it, played on to the beat of `scene`."""
    w = shipped_world()
    state = replace(walk(), ending=Reached(ending, "patron", "light", "abner"))
    for _ in range(200):
        beat = counter(state, w)
        if beat == scene:
            return state
        state = apply(state, EndSlot() if beat is None else Next(), w)
    raise AssertionError(scene)


def acts_served(state: State) -> list[str | None]:
    view = counter_view(state, shipped_world())
    assert view is not None
    return [x.act for x in view.lines]


def test_the_cup_card_before_the_drink_is_served_with_the_drink_on_the_next_line():
    state = at_scene("sent_home", "sent_drink")
    served = acts_served(state)
    assert served[:2] == [None, "Drink"]
    assert acts_served(state) == served, "a reload serves the same"


def test_the_lamp_card_before_the_dark_is_served_with_the_lamp_on_the_next_line():
    state = at_scene("nine_nights", "nine_dusk")
    served = acts_served(state)
    assert [a for a in served if a is not None] == ["Set the lamp in the window"]
    assert served.index("Set the lamp in the window") > 0
    assert acts_served(state) == served, "a reload serves the same"
