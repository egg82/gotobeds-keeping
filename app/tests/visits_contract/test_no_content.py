"""`World(calendar)` has no content, so no slot holds a beat and every calendar rule holds unchanged."""
import random
from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app.engine import (NO_CONTENT, Command, EndSlot, Next, Refused, Serve, State, Trade, Wait, WaitFor, World, apply,
                                 counter, new_game, preview_wait, replay)

from tests.visits_contract import build as b

TARGETS = ["tue", "wed", "thu", "fri", "ghost", "nobody"]


def commands(seed: int, n: int) -> list[Command]:
    rng = random.Random(seed)
    pool: list[Callable[[], Command]] = [lambda: EndSlot(), lambda: Wait(rng.randint(-1, 7)),
                                         lambda: WaitFor(rng.choice(TARGETS))]
    return [rng.choice(pool)() for _ in range(n)]


def run(seed: int, w: World, log: list[Command]) -> list[State | str]:
    state = new_game(seed, w)
    seen: list[State | str] = []
    for command in log:
        try:
            state = apply(state, command, w)
            seen.append(state)
        except Refused as refused:
            seen.append(refused.reason)
    return seen


def test_a_world_of_just_a_calendar_has_the_no_content_content_and_no_cases() -> None:
    w = World(b.calendar())
    assert w.content == NO_CONTENT
    assert dict(w.cases) == {}


def test_a_new_game_has_nothing_behind_it() -> None:
    state = new_game(3, World(b.calendar()))
    assert (state.beat, state.ledger, state.results) == (0, (), ())
    assert (state.day, state.hours_left) == (1, b.hours("morning"))


def test_no_slot_holds_a_beat() -> None:
    w = World(b.calendar())
    state = new_game(1, w)
    for _ in range(12):
        assert counter(state, w) is None
        state = apply(state, EndSlot(), w)


@pytest.mark.parametrize("command", [Next(), Serve("d_three", "c1", "r1"), Trade("t_one")])
def test_the_visit_commands_are_refused_with_nothing_there(command: Command) -> None:
    w = World(b.calendar())
    state = new_game(1, w)
    code = "nothing_here" if isinstance(command, Next) else "not_here"
    assert b.refusal(state, command, w) == code


@pytest.mark.parametrize("seed", range(25))
def test_play_is_the_same_with_content_that_places_no_day(seed: int) -> None:
    bare = World(b.calendar())
    unplaced = b.world([])
    log = commands(seed, 40)

    def unstocked(seen: list[State | str]) -> list[State | str]:
        return [s if isinstance(s, str) else replace(s, stock=()) for s in seen]
    # The content's `on_hand` stocks the shop on day one; nothing these commands do touches it.
    assert unstocked(run(seed, bare, log)) == unstocked(run(seed, unplaced, log))


@pytest.mark.parametrize("seed", range(10))
def test_play_never_touches_the_visit_fields(seed: int) -> None:
    w = World(b.calendar())
    for state in run(seed, w, commands(seed, 40)):
        if not isinstance(state, str):
            assert (state.beat, state.ledger, state.results) == (0, (), ())


def test_replay_and_preview_take_a_bare_world() -> None:
    w = World(b.calendar())
    log = [EndSlot(), Wait(2), WaitFor("wed")]
    state = replay(5, log, w)
    assert state.day == 3
    preview = preview_wait(new_game(5, w), w, "wed")
    assert (preview.arrives.day, [d.day for d in preview.days], preview.due) == (3, [1, 2], ())


def test_calendar_refusals_hold_unchanged() -> None:
    w = World(b.calendar())
    state = new_game(1, w)
    assert b.refusal(state, Wait(0), w) == "bad_hours"
    assert b.refusal(state, Wait(99), w) == "not_enough_hours"
    assert b.refusal(state, WaitFor("nobody"), w) == "unknown_target"
    assert b.refusal(state, WaitFor("ghost"), w) == "no_such_day"
    closed = apply(state, WaitFor("wed"), w)
    assert b.refusal(closed, Wait(1), w) == "slot_closed"
