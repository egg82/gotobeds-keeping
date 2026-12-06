"""A heavy beat's own closing line (`engine/counter/idle.py`, `aftermath`; docs/decisions/days.md, "A slot with nothing
more in it closes on a vignette, and the odd one is off"): a done slot that played a beat naming an `aftermath` closes on
that line, the latest one's if it played two, and draws nothing; the next slot draws as normal."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (NO_CONTENT, Command, Days, EndSlot, Next, PlayedDay, Riding, Scene, Slot, State, Visit,
                                 World, apply, calendar_from_data, closing, closing_line, new_game, replay)

from .test_idle import IDLE, SEASONS

CALENDAR = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                               "moon": {"source": "none", "phases": []}})

SCENES = (Scene("heavy", (), (), "draft", aftermath="l_heavy"), Scene("plain", (), (), "draft"),
          Scene("later", (), (), "draft", aftermath="l_later"), Scene("after", (), (), "draft"))


def world(morning: tuple[str, ...], night: tuple[str, ...] = ()) -> World:
    beats = {Slot.MORNING: morning, Slot.AFTERNOON: ("after",), Slot.NIGHT: night}
    days = Days((PlayedDay(1, beats, False, "draft"),), ())
    return World(CALENDAR, replace(NO_CONTENT, idle=IDLE, days=days, scenes=SCENES))


def through(w: World, log: list[Command]) -> tuple[list[str | None], State]:
    """The closing line each `EndSlot` in `log` was asked on, with the state after the whole log."""
    state, said = new_game(5, w), list[str | None]()
    for c in log:
        if isinstance(c, EndSlot):
            said.append(closing_line(state, w))
        state = apply(state, c, w)
    return said, state


def test_a_slot_that_played_a_heavy_beat_closes_on_its_line_and_draws_nothing() -> None:
    w = world(("heavy", "plain"))
    state = apply(apply(new_game(5, w), Next(), w), Next(), w)
    assert closing_line(state, w) == "l_heavy" and closing(state, w) is None
    ended = apply(state, EndSlot(), w)
    assert ended.slot is Slot.AFTERNOON and ended.draws == ()
    control = world(("plain", "plain"))
    plain = apply(apply(new_game(5, control), Next(), control), Next(), control)
    vignette = closing(plain, control)
    assert vignette is not None and closing_line(plain, control) == vignette.line
    assert dict(apply(plain, EndSlot(), control).draws)["idle.off"] == 1, "without an aftermath the slot draws"


def test_the_next_slot_draws_as_normal_and_replay_says_the_same() -> None:
    w = world(("heavy",))
    log: list[Command] = [Next(), EndSlot(), Next(), EndSlot()]
    said, state = through(w, log)
    assert said[0] == "l_heavy"
    assert said[1] is not None and said[1].startswith("l_") and said[1] != "l_heavy", "the afternoon closes on a vignette"
    assert dict(state.draws)["idle.off"] == 1
    assert state == replay(5, log, w)


def test_the_latest_heavy_beat_of_the_slot_names_the_line() -> None:
    w = world(("heavy", "later", "plain"))
    state = apply(apply(apply(new_game(5, w), Next(), w), Next(), w), Next(), w)
    assert closing_line(state, w) == "l_later"


def test_a_heavy_beat_not_yet_played_or_played_at_night_names_nothing() -> None:
    w = world(("plain", "heavy"))
    one = apply(new_game(5, w), Next(), w)
    assert closing_line(one, w) is None, "the slot is not done while the heavy beat is still to come"
    played = State(seed=5, day=1, slot=Slot.MORNING, hours_left=4, turn=2, beat=1, results=(("heavy", "seen"),))
    assert closing_line(played, world(("heavy",))) == "l_heavy"
    at_night = replace(played, slot=Slot.NIGHT, hours_left=6)
    assert closing_line(at_night, world((), night=("heavy",))) is None


@pytest.mark.parametrize("first", ["coat", "sage"])
def test_any_other_beats_line_outranks_a_riding_scenes_that_came_after_it(first: str) -> None:
    visit = Visit("coat", "pat", "ask", (), None, (), {}, False, None, (), (), "draft", aftermath="l_coat")
    sage = Scene("sage", (), (), "draft", aftermath="l_sage")
    report = Scene("report", (), (), "draft", aftermath="l_report")
    beats = {Slot.MORNING: (first,), Slot.AFTERNOON: (), Slot.NIGHT: ()}
    days = Days((PlayedDay(1, beats, False, "draft"),), (), (Riding("report"),))
    w = World(CALENDAR, replace(NO_CONTENT, idle=IDLE, days=days, scenes=(sage, report), visits=(visit,)))
    state = State(seed=5, day=1, slot=Slot.MORNING, hours_left=4, turn=2, beat=2,
                  results=((first, "seen"), ("report", "seen")))
    assert closing_line(state, w) == f"l_{first}"
    assert closing_line(replace(state, results=(("report", "seen"),)), w) == "l_report", "a report alone keeps its line"
