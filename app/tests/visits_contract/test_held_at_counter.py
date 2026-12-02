"""A beat at the counter stays there until it goes: a command that makes a beat passed over earlier in the slot come now
brings that beat after the one at the counter, never in its place, so nothing comes to the counter twice
(docs/decisions.md, "A beat at the counter stays until it goes"). Here `s_two` comes only once `d_three` is cured, which
happens when its owed tea is handed over from the ledger."""
from typing import Any

import pytest

from gotobeds_app.engine import EndSlot, HandOver, Next, Serve, State, Trade, World, apply, content_from_data, counter

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED = Serve("d_three", "c1", "r1")  # cured_a: owes tea, nine held
XFAIL = pytest.mark.xfail(strict=True, reason="#352: a passed-over beat takes the counter's place")


def held_world(morning: list[str]) -> World:
    data: dict[str, Any] = s.content_data([(1, b.day_of(morning))])
    for scene in data["scenes"]:
        if scene["id"] == "s_two":
            scene["when"] = {"beat": "d_three", "is": ["cured_a"]}
    return World(b.calendar(), content_from_data(data), b.cases())


def at_counter(state: State, w: World) -> list[str]:
    """Each beat that comes to the counter, letting each go in turn, to the slot's end."""
    out: list[str] = []
    while (beat := counter(state, w)) is not None:
        out.append(beat)
        state = apply(state, Next(), w)
    return out


@XFAIL
def test_a_scene_at_the_counter_stays_and_the_beat_a_hand_over_brings_comes_after_it() -> None:
    w = held_world(["d_three", "s_two", "s_one", "t_one"])
    served = apply(b.start(w), CURED, w)
    assert counter(served, w) == "s_one"  # s_two passed over: d_three is owed, not yet cured
    handed = apply(served, HandOver("d_three"), w)
    assert counter(handed, w) == "s_one"
    assert at_counter(handed, w) == ["s_one", "s_two", "t_one"]


@XFAIL
def test_a_visit_at_the_counter_stays_too_and_trading_with_it_brings_the_next() -> None:
    w = held_world(["d_three", "s_two", "t_one"])
    handed = apply(apply(b.start(w), CURED, w), HandOver("d_three"), w)
    assert counter(handed, w) == "t_one"
    traded = apply(handed, Trade("t_one"), w)
    assert counter(traded, w) == "s_two"
    assert at_counter(traded, w) == ["s_two"]


@XFAIL
def test_ending_the_slot_lets_the_held_beat_go_first_and_the_one_brought_after_it() -> None:
    w = held_world(["d_three", "s_two", "s_one"])
    handed = apply(apply(b.start(w), CURED, w), HandOver("d_three"), w)
    ended = apply(handed, EndSlot(), w)
    assert [r for r in ended.results if r[1] == "seen"] == [("s_one", "seen"), ("s_two", "seen")]
    assert ended.passed == ("s_two",)


def test_a_beat_passed_over_that_never_comes_stays_behind_once_a_later_one_goes() -> None:
    w = held_world(["d_three", "s_two", "s_one"])
    gone = apply(apply(b.start(w), CURED, w), Next(), w)
    assert counter(apply(gone, HandOver("d_three"), w), w) is None
