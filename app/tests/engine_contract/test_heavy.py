"""A heavy beat's warm line and the `once` vignettes (`engine/counter/idle.py`): a slot that played a `heavy` beat with no
`aftermath` closes on a warm line, so does the next slot of the day, a later day goes back to the bags, and a warm line fills
an `aftermath`, never replaces it. A `once` vignette is said at the first closing it can, then never again; a vignette held
back from early days draws from streams of its own."""
from dataclasses import replace

from gotobeds_app.engine import (NO_CONTENT, Command, Days, EndSlot, Idle, Next, PlayedDay, Scene, Slot, State, Vignette,
                                 World, apply, calendar_from_data, closing_line, new_game, replay)

from gotobeds_app.engine.counter.said import was_said

from .test_idle import SEASONS, VIGNETTES

CALENDAR = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                               "moon": {"source": "none", "phases": []}})
WARM = (Vignette("w_a", "l_warm_a", False, None, "draft"), Vignette("w_b", "l_warm_b", False, None, "draft"))
WARM_LINES = {"l_warm_a", "l_warm_b"}
ONCE = (Vignette("late", "l_late", False, None, "draft", from_day=3), Vignette("pm", "l_pm", False, None, "draft", slot="afternoon"))
IDLE = Idle(4, VIGNETTES, "draft", WARM, ONCE)
SCENES = (Scene("heavy", (), (), "draft", heavy=True), Scene("heavy2", (), (), "draft", heavy=True), Scene("plain", (), (), "draft"),
          Scene("both", (), (), "draft", aftermath="l_both", heavy=True))


def world(morning: tuple[str, ...], days: int = 4, idle: Idle = IDLE) -> World:
    placed = tuple(PlayedDay(d, {Slot.MORNING: morning if d == 1 else (), Slot.AFTERNOON: ("plain",) if d == 1 else (),
                                 Slot.NIGHT: ()}, False, "draft")
                   for d in range(1, days + 1))
    return World(CALENDAR, replace(NO_CONTENT, idle=idle, days=Days(placed, ()), scenes=SCENES))


def lines(w: World, log: list[Command], seed: int = 5) -> list[str | None]:
    """The closing line each `EndSlot` in `log` was asked on."""
    state, said = new_game(seed, w), list[str | None]()
    for c in log:
        if isinstance(c, EndSlot):
            said.append(closing_line(state, w))
        state = apply(state, c, w)
    return said


def at(w: World, day: int, slot: Slot, results: tuple[tuple[str, str], ...], draws: tuple[tuple[str, int], ...] = ()) -> State:
    """A state at the start of a slot, nothing at the counter (`beat` past the slot's beats), with `results` behind it."""
    return replace(new_game(5, w), day=day, slot=slot, hours_left=4, beat=len(w.content.days.played[0].beats[slot]) if day == 1 else 0,
                   results=results, draws=draws)


def close_on(state: State, w: World) -> State:
    return apply(state, EndSlot(), w)


def test_a_heavy_beat_with_no_aftermath_closes_its_own_slot_on_a_warm_line_and_the_next_does_not() -> None:
    w = world(("heavy",))
    morning = at(w, 1, Slot.MORNING, (("heavy", "seen"),))
    assert closing_line(morning, w) in WARM_LINES
    afternoon = replace(close_on(morning, w), beat=1)
    assert afternoon.slot is Slot.AFTERNOON and closing_line(afternoon, w) not in WARM_LINES, "one warm line per heavy beat"


def test_a_warm_line_fills_an_aftermath_and_is_owed_to_the_next_closing_that_day() -> None:
    w = world(("both",))
    morning = at(w, 1, Slot.MORNING, (("both", "seen"),))
    assert closing_line(morning, w) == "l_both"
    afternoon = replace(close_on(morning, w), beat=1)
    assert closing_line(afternoon, w) in WARM_LINES


def test_a_beat_that_ends_its_day_hands_the_warm_line_to_the_next_played_days_first_closing() -> None:
    w = world(("plain",))
    night = at(w, 1, Slot.NIGHT, (("heavy", "seen"),))
    assert closing_line(replace(night, day=2, slot=Slot.MORNING, beat=0), w) in WARM_LINES


def test_an_aftermath_on_that_first_closing_moves_the_warm_line_to_the_next_closing_that_day() -> None:
    w = world(("plain",))
    heavy = (("heavy", "seen"),)
    day2 = at(w, 2, Slot.MORNING, heavy)
    both = replace(day2, results=(*heavy, ("both", "seen")))
    w = World(CALENDAR, replace(w.content, days=Days((*w.content.days.played[:1], PlayedDay(2, {Slot.MORNING: ("both",), Slot.AFTERNOON: ("plain",), Slot.NIGHT: ()}, False, "draft"),
                                                         *w.content.days.played[2:]), ())))
    both = replace(both, beat=1)
    assert closing_line(both, w) == "l_both"
    afternoon = replace(close_on(both, w), slot=Slot.AFTERNOON, beat=1)
    assert closing_line(afternoon, w) in WARM_LINES


def test_a_warm_line_nobody_could_take_is_dropped_by_the_end_of_the_next_played_day() -> None:
    w = world(("plain",), days=4)
    heavy = (("heavy", "seen"),)
    day2 = at(w, 2, Slot.MORNING, heavy, (("idle.warm.first", 1), ("idle.warm.next", 2)))
    day3 = replace(day2, day=3)
    assert closing_line(day3, w) not in WARM_LINES
    assert dict(close_on(day3, w).draws)["idle.warm.mark"] == 1, "settled by being dropped"
    assert closing_line(replace(close_on(day3, w), day=4), w) not in WARM_LINES


def test_two_heavy_beats_owe_two_lines_never_in_a_row() -> None:
    w = world(("heavy", "heavy2"))
    both = (("heavy", "seen"), ("heavy2", "seen"))
    morning = at(w, 1, Slot.MORNING, both)
    assert closing_line(morning, w) in WARM_LINES
    afternoon = replace(close_on(morning, w), beat=1)
    assert closing_line(afternoon, w) not in WARM_LINES, "a warm line is never followed by another"
    day2 = replace(close_on(afternoon, w), day=2, slot=Slot.MORNING, beat=0)
    assert closing_line(day2, w) in WARM_LINES, "the second heavy beat's line comes at the next closing it can"
    assert closing_line(close_on(day2, w), w) not in WARM_LINES


def test_a_calm_vignette_waits_out_a_heavy_beat() -> None:
    calm = Idle(4, VIGNETTES, "draft", WARM, (Vignette("calm", "l_calm", False, None, "draft", calm=True),))
    w = world(("heavy",), idle=calm)
    heavy = at(w, 1, Slot.MORNING, (("heavy", "seen"),), (("idle.warm.rest", 1),))
    assert closing_line(heavy, w) != "l_calm"
    assert closing_line(at(w, 1, Slot.MORNING, ()), w) == "l_calm"


def test_a_once_vignette_is_said_at_its_first_closing_and_never_again() -> None:
    w = world(("plain",), days=5)
    state, said = new_game(5, w), list[str | None]()
    state = replace(state, day=3, slot=Slot.MORNING, hours_left=4)
    for _ in range(3):
        said.append(closing_line(state, w))
        ended = apply(state, EndSlot(), w)
        state = replace(state, draws=ended.draws, said=ended.said)
    assert said[0] == "l_late" and "l_late" not in said[1:]
    assert was_said(state, "l_late")


def test_a_once_vignette_waits_for_its_day_and_its_slot() -> None:
    w = world(("plain",), days=5)
    early = replace(new_game(5, w), day=2, slot=Slot.AFTERNOON, hours_left=4)
    assert closing_line(early, w) == "l_pm", "the afternoon one has no day to wait for"
    assert closing_line(replace(early, slot=Slot.MORNING), w) != "l_late", "the day-3 one is not yet"


def test_a_held_back_vignette_comes_in_on_its_day_and_early_days_draw_from_streams_of_their_own() -> None:
    held = Idle(4, (*VIGNETTES, Vignette("held", "l_held", False, None, "draft", from_day=3)), "draft", (), ())
    w = world(("plain",), days=4, idle=held)
    early = replace(new_game(5, w), day=2)
    assert held.pool(False, "cold", 2) == held.pool(False, "cold", None)[:-1]
    assert held.pool(False, "cold", 3) == held.pool(False, "cold", None)
    after = apply(early, EndSlot(), w)
    assert "idle.plain.cold.before3" in dict(after.draws) and "idle.plain.cold" not in dict(after.draws)
    assert held.held("cold", 3) is None and held.held("cold", 2) == 3


def test_replay_says_the_same_with_warm_and_once_lines() -> None:
    w = world(("heavy",))
    log: list[Command] = [Next(), EndSlot(), Next()]
    state = new_game(5, w)
    for c in log:
        state = apply(state, c, w)
    assert state == replay(5, log, w)
