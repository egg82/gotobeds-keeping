"""A return scene queued for the morning an ending is reached plays before the ending is fixed
(docs/decisions/endings.md, "Once an ending is fixed, play is its own scenes"): its hand-over is made while the save can
still change, and the ending fixed is the one picked from the save after it."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Open, Slot, State, apply, counter, ending
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.sim.story.endings import check_ending
from tests.ending_contract.shipped_walk import shipped_world, walk
from tests.ending_contract.test_walk import crossing

RETURN = "abner_back_for_angelica"
SET_ASIDE = Open("abner_maud_dropsy", 999, owes="angelica_draught", outcome="abner_angelica", set_aside=True)


def _morning_of_the_walk() -> State:
    """The first morning after the night that took the last years, Abner's angelica set aside for him."""
    return apply(replace(crossing(), ledger=(SET_ASIDE,)), EndSlot(), shipped_world())


def _morning_of_the_ending_day() -> State:
    """The morning the return plays, on a save that works no night, Abner's angelica set aside for him: the day after the
    last played day, which the ending day follows."""
    w = shipped_world()
    assert w.content.endings is not None
    eve = max(d.day for d in w.content.days.played if d.day < w.content.endings.day)
    state = walk(until=eve)
    while not (state.day == eve and state.slot is Slot.NIGHT):
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    while counter(state, w) is not None:
        state = apply(state, Next(), w)
    return apply(replace(state, ledger=(SET_ASIDE,)), EndSlot(), w)


@pytest.mark.parametrize(("morning", "kind"), [(_morning_of_the_walk, "marsh"), (_morning_of_the_ending_day, "shop")])
def test_a_queued_return_plays_before_the_ending_is_fixed(morning: Callable[[], State], kind: str) -> None:
    w, state = shipped_world(), morning()
    assert counter(state, w) == RETURN and state.ending is None
    after = apply(state, Next(), w)
    assert after.ledger == ()
    while after.ending is None:
        after = apply(after, EndSlot() if counter(after, w) is None else Next(), w)
    assert after.ending.kind == kind
    assert after.ending == ending(replace(after, ending=None), w), "the ending is the one the save picks after the return"
    assert not check_ending(state, after, w)
    assert counter(after, w) is not None, "the ending's own scenes come next"


def _walk_morning(state: State) -> list[tuple[str, str]]:
    """The beats the morning of the walk shows from `state`, each with the text of its first line, as the counter route
    serves them."""
    w, shown = shipped_world(), list[tuple[str, str]]()
    while (view := counter_view(state, w)) is not None:
        shown.append((view.beat, "".join(span.text for span in view.lines[0].spans)))
        state = apply(state, Next(), w)
    return shown


def test_the_walk_after_a_return_opens_with_the_visitor_going_and_without_it_the_plain_dawn() -> None:
    after = _walk_morning(_morning_of_the_walk())
    assert [b for b, _ in after] == [RETURN, "marsh_dawn_returned", "marsh_years", "marsh_figure"]
    assert after[1][1].startswith("The shop bell is still swinging behind Abner when")
    plain = _walk_morning(apply(crossing(), EndSlot(), shipped_world()))
    assert [b for b, _ in plain] == ["marsh_dawn", "marsh_years", "marsh_figure"]
    assert plain[0][1].startswith("At first light")


def test_a_return_shown_on_an_earlier_day_does_not_change_the_walk_morning() -> None:
    w = shipped_world()
    earlier = replace(crossing(), returned=(crossing().day, "abner"))
    assert [b for b, _ in _walk_morning(apply(earlier, EndSlot(), w))][0] == "marsh_dawn"
