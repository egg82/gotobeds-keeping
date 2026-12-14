"""Each serious-echo group with a second line plays it (docs/decisions/counter.md, "A serious case let down is echoed by
its ailment"): the first line has shown on a winter ending, and the same villager's ailment let down the same way in
the green season echoes with the second line, not the first and not nothing. A planted state on the echo's day, since
walking there costs a year; the content check only proves a group has an echo, not that its second line is keyed right."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter, new_game
from gotobeds_app.engine.counter.lapsing.pool_echo import window
from gotobeds_app.engine.state import replace
from gotobeds_app.services import shipped

WORLD = shipped().world()
POOL = WORLD.content.customers
assert POOL is not None and POOL.echoes is not None
RULE = POOL.echoes
WINTER, GREEN = 5, 100
"""The days a first and a second ending of a group are written from: one in the winter, one in the green season."""

GROUPS = [(who, visit, ail, result) for who, visit, ail in (
    ("amos", "amos_hands_festered", "festered"), ("amos", "amos_cough_feverish", "chest"),
    ("amos", "amos_tooth_abscess", "abscess"), ("ivy", "ivy_hands_festered", "festered"),
    ("ivy", "ivy_cough_feverish", "chest"), ("wilf", "wilf_hands_festered", "festered"),
    ("hob", "hob_hands_festered", "festered")) for result in ("left", "missed")]


def _beats(state: State) -> list[str]:
    """The beats that come to the counter on `state`'s day, played in order."""
    day, out = state.day, list[str]()
    while state.day == day and state.slot is not Slot.NIGHT:
        beat = counter(state, WORLD)
        out += [beat] if beat else []
        state = apply(state, Next() if beat else EndSlot(), WORLD)
    return out


@pytest.mark.parametrize(("who", "visit", "ail", "result"), GROUPS)
def test_the_second_ending_of_a_group_is_echoed_by_its_second_line(who: str, visit: str, ail: str, result: str) -> None:
    first, second = f"echo_{who}_{ail}_{result}_1", f"echo_{who}_{ail}_{result}_2"
    later = f"{visit}_green"
    shown_on = window(WORLD, WINTER, RULE, visit)[0]
    day = window(WORLD, GREEN, RULE, later)[0]
    state = replace(new_game(6, WORLD), day=day, slot=Slot.MORNING, let_down=((visit, result, WINTER), (later, result, GREEN)),
                    pool_echoes=((first, shown_on),), results=((first, "seen"),))
    beats = _beats(state)
    assert second in beats and first not in beats
