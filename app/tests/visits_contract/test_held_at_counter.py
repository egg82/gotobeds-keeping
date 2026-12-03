"""A beat at the counter stays there until it goes: a command that makes a beat passed over earlier in the slot come now
brings that beat after the one at the counter, never in its place, so nothing comes to the counter twice
(docs/decisions.md, "A beat at the counter stays until it goes"). Here `s_two` comes only once `d_three` is cured, which
happens when its owed tea is handed over from the ledger. The scenes' cast is `nell`, not d_three's villager `wilf`, so
handing the tea over ends no scene (`counter/hand_over.py`), except where a test casts `wilf` as the one waiting."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import (EndSlot, HandOver, Next, Serve, State, Trade, World, apply, content_from_data, counter,
                                 preview_end_slot)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED = Serve("d_three", "c1", "r1")  # cured_a: owes tea, nine held


def held_world(morning: list[str], waiting: str | None = None) -> World:
    """`morning`'s beats, `s_two` coming once d_three is cured; the scene `waiting`, if any, is `wilf` waiting for the tea."""
    data: dict[str, Any] = s.content_data([(1, b.day_of(morning))])
    data["villagers"].append({"id": "nell", "name": "Nell", "role": "patron", "source": "draft"})
    for scene in data["scenes"]:
        scene["cast"] = ["wilf"] if scene["id"] == waiting else ["nell"]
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


def test_a_scene_at_the_counter_stays_and_the_beat_a_hand_over_brings_comes_after_it() -> None:
    w = held_world(["d_three", "s_two", "s_one", "t_one"])
    served = b.owing(b.start(w), w, CURED, "tea")
    assert counter(served, w) == "s_one"  # s_two passed over: d_three is owed, not yet cured
    handed = apply(served, HandOver("d_three"), w)
    assert counter(handed, w) == "s_one"
    assert at_counter(handed, w) == ["s_one", "s_two", "t_one"]


def test_a_hand_over_that_ends_the_scene_waiting_for_it_still_brings_the_beat_it_cures_next() -> None:
    w = held_world(["d_three", "s_two", "s_one", "t_one"], waiting="s_one")
    served = b.owing(b.start(w), w, CURED, "tea")
    assert counter(served, w) == "s_one"
    handed = apply(served, HandOver("d_three"), w)
    assert handed.results.count(("s_one", "seen")) == 1
    assert counter(handed, w) == "s_two"
    assert at_counter(handed, w) == ["s_two", "t_one"]


def test_a_visit_at_the_counter_stays_too_and_trading_with_it_brings_the_next() -> None:
    w = held_world(["d_three", "s_two", "t_one"])
    handed = apply(b.owing(b.start(w), w, CURED, "tea"), HandOver("d_three"), w)
    assert counter(handed, w) == "t_one"
    traded = apply(handed, Trade("t_one"), w)
    assert counter(traded, w) == "s_two"
    assert at_counter(traded, w) == ["s_two"]


def test_ending_the_slot_lets_the_held_beat_go_first_and_the_one_brought_after_it() -> None:
    w = held_world(["d_three", "s_two", "s_one"])
    handed = apply(b.owing(b.start(w), w, CURED, "tea"), HandOver("d_three"), w)
    ended = apply(handed, EndSlot(), w)
    assert [r for r in ended.results if r[1] == "seen"] == [("s_one", "seen"), ("s_two", "seen")]
    assert ended.passed == ("s_two",)


def test_a_beat_passed_over_that_never_comes_stays_behind_once_a_later_one_goes() -> None:
    w = held_world(["d_three", "s_two", "s_one"])
    gone = apply(b.owing(b.start(w), w, CURED, "tea"), Next(), w)
    assert counter(apply(gone, HandOver("d_three"), w), w) is None


def test_a_beat_held_from_an_earlier_command_stays_too_when_one_queued_ahead_of_it_comes_back() -> None:
    w = held_world(["d_three", "t_one"])
    served = b.owing(b.start(w), w, CURED, "tea")
    queued = replace(served, next_up=("s_two", "s_one"))  # s_two waits on the cure; s_one is at the counter
    assert counter(queued, w) == "s_one"
    handed = apply(queued, HandOver("d_three"), w)
    assert at_counter(handed, w) == ["s_one", "s_two", "t_one"]


def test_one_queued_that_does_not_come_goes_behind_with_the_beat_after_it() -> None:
    w = held_world(["d_three", "t_one", "s_one"])
    queued = replace(b.owing(b.start(w), w, CURED, "tea"), next_up=("s_two",))  # s_two waits on the cure
    gone = apply(queued, Next(), w)  # t_one goes, and s_two with it
    assert at_counter(apply(gone, HandOver("d_three"), w), w) == ["s_one"]


def test_ending_the_slot_lets_go_a_beat_the_one_before_it_makes_come_as_next_does() -> None:
    """`s_two` is placed first and waits on `s_one` being seen: it comes once `s_one` goes, by `Next` or by `EndSlot`."""
    data: dict[str, Any] = s.content_data([(1, b.day_of(["s_two", "s_one", "t_one"]))])
    data["villagers"].append({"id": "nell", "name": "Nell", "role": "patron", "source": "draft"})
    for scene in data["scenes"]:
        scene["cast"] = ["nell"]
        if scene["id"] == "s_two":
            scene["when"] = {"beat": "s_one", "is": ["seen"]}
    w = World(b.calendar(), content_from_data(data), b.cases())
    start = b.start(w)
    assert at_counter(start, w) == ["s_one", "s_two", "t_one"]
    preview = preview_end_slot(start, w)
    assert [a.beat for a in preview.ahead] == ["s_one", "s_two", "t_one"]
    assert [r for r in apply(start, EndSlot(), w).results if r[1] == "seen"] == [("s_one", "seen"), ("s_two", "seen")]


def test_ending_the_slot_writes_the_grimoire_between_beats_as_next_does() -> None:
    """`s_two` is placed after `s_one` and waits on a name written on Ebba's list once `s_one` is seen: the entry is written after
    `s_one` goes, so `s_two` comes, whichever way `s_one` goes."""
    data: dict[str, Any] = s.content_data([(1, b.day_of(["s_one", "s_two", "t_one"]))])
    data["villagers"].append({"id": "nell", "name": "Nell", "role": "patron", "source": "draft"})
    data["grimoire"] = {"tags": [], "entries": [{"id": "list_nell", "about": {"list": "nell"}, "hand": "mine", "kind": "fact",
                                        "text": "Nell", "learned": {"beat": "s_one", "is": ["seen"]}, "source": "draft"}]}
    for scene in data["scenes"]:
        scene["cast"] = ["nell"]
        if scene["id"] == "s_two":
            scene["when"] = {"hold": "names", "is": ["one"]}
    w = World(b.calendar(), content_from_data(data), b.cases())
    start = b.start(w)
    assert at_counter(start, w) == ["s_one", "s_two", "t_one"]
    assert [a.beat for a in preview_end_slot(start, w).ahead] == ["s_one", "s_two", "t_one"]
    assert [r for r in apply(start, EndSlot(), w).results if r[1] == "seen"] == [("s_one", "seen"), ("s_two", "seen")]


@pytest.mark.xfail(strict=True, reason="Next holds before it writes (#471)")
def test_next_brings_a_beat_placed_before_that_waits_on_the_entry_the_beat_at_the_counter_writes() -> None:
    """`s_two` is placed first and waits on a name written on Ebba's list once `s_one` is seen: the one `Next` that lets
    `s_one` go brings it, as the end of the slot does."""
    data: dict[str, Any] = s.content_data([(1, b.day_of(["s_two", "s_one", "t_one"]))])
    data["villagers"].append({"id": "nell", "name": "Nell", "role": "patron", "source": "draft"})
    data["grimoire"] = {"tags": [], "entries": [{"id": "list_nell", "about": {"list": "nell"}, "hand": "mine", "kind": "fact",
                                        "text": "Nell", "learned": {"beat": "s_one", "is": ["seen"]}, "source": "draft"}]}
    for scene in data["scenes"]:
        scene["cast"] = ["nell"]
        if scene["id"] == "s_two":
            scene["when"] = {"hold": "names", "is": ["one"]}
    w = World(b.calendar(), content_from_data(data), b.cases())
    start = b.start(w)
    assert counter(start, w) == "s_one"
    assert [a.beat for a in preview_end_slot(start, w).ahead] == ["s_one", "s_two", "t_one"]
    assert counter(apply(start, Next(), w), w) == "s_two"
