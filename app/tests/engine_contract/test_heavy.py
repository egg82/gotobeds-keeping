"""A heavy beat's warm line and the `once` vignettes (`engine/counter/idle.py`): a slot that played a `heavy` beat with no
`aftermath` closes on a warm line, so does the next slot of the day, a later day goes back to the bags, and a warm line fills
an `aftermath`, never replaces it. A `once` vignette is said at the first closing it can, then never again; a vignette held
back from early days draws from streams of its own."""
from dataclasses import replace

from gotobeds_app.engine import (NO_CONTENT, Command, Days, EndSlot, Idle, Next, PlayedDay, Scene, Slot, Vignette,
                                 World, apply, calendar_from_data, closing_line, new_game, replay)

from .test_idle import SEASONS, VIGNETTES

CALENDAR = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                               "moon": {"source": "none", "phases": []}})
WARM = (Vignette("w_a", "l_warm_a", False, None, "draft"), Vignette("w_b", "l_warm_b", False, None, "draft"))
WARM_LINES = {"l_warm_a", "l_warm_b"}
ONCE = (Vignette("late", "l_late", False, None, "draft", from_day=3), Vignette("pm", "l_pm", False, None, "draft", slot="afternoon"))
IDLE = Idle(4, VIGNETTES, "draft", WARM, ONCE)
SCENES = (Scene("heavy", (), (), "draft", heavy=True), Scene("plain", (), (), "draft"),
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


def test_a_heavy_beat_with_no_aftermath_closes_its_slot_and_the_next_on_a_warm_line() -> None:
    got = lines(world(("heavy",)), [Next(), EndSlot(), Next()])
    assert got[0] in WARM_LINES
    state = new_game(5, world(("heavy",)))
    w = world(("heavy",))
    for c in (Next(), EndSlot(), Next()):
        state = apply(state, c, w)
    assert state.slot is Slot.AFTERNOON and closing_line(state, w) in WARM_LINES


def test_the_slot_after_the_warm_ones_and_a_later_day_go_back_to_the_bags() -> None:
    w = world(("heavy",), days=2)
    state = new_game(5, w)
    for c in (Next(), EndSlot(), Next()):
        state = apply(state, c, w)
    day2 = replace(state, day=2, slot=Slot.AFTERNOON, hours_left=4, turn=0, beat=0)
    assert closing_line(day2, w) not in WARM_LINES


def test_a_warm_line_fills_an_aftermath_and_never_replaces_it() -> None:
    w = world(("both",))
    state = new_game(5, w)
    state = apply(state, Next(), w)
    assert closing_line(state, w) == "l_both"
    for c in (EndSlot(), Next()):
        state = apply(state, c, w)
    assert closing_line(state, w) in WARM_LINES


def test_a_slot_that_played_nothing_heavy_draws_no_warm_line() -> None:
    w = world(("plain",))
    state = new_game(5, w)
    state = apply(state, Next(), w)
    assert closing_line(state, w) not in WARM_LINES
    for c in (EndSlot(), Next()):
        state = apply(state, c, w)
    assert closing_line(state, w) not in WARM_LINES


def test_a_once_vignette_is_said_at_its_first_closing_and_never_again() -> None:
    w = world(("plain",), days=5)
    state, said = new_game(5, w), list[str | None]()
    state = replace(state, day=3, slot=Slot.MORNING, hours_left=4)
    for _ in range(3):
        said.append(closing_line(state, w))
        state = replace(state, draws=apply(state, EndSlot(), w).draws)
    assert said[0] == "l_late" and "l_late" not in said[1:]
    assert dict(state.draws)["idle.once.late"] == 1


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
