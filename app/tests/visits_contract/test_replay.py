"""A save is its seed plus the log: replay reproduces live play, a refused command changes nothing, and random play keeps
the state's invariants."""
import random

import pytest

from gotobeds_app.engine import (Command, EndSlot, Next, Refused, Serve, Slot, State, Trade, Wait, WaitFor, World,
                                 apply, counter, new_game, preview_wait, replay)

from tests.visits_contract import build as b

Step = tuple[State, Command, State | str]
"""One command tried: the state before, the command, and the state after or the refusal code."""

DAYS = (
    (1, b.DAY1),
    (2, b.day_of(["d_alt", "t_one", "d_two"], ["s_one"], ["d_free", "d_one"])),
    (3, b.DAY3),
    (5, b.day_of(["t_one", "t_two", "d_three"], ["d_one"], ["s_two"])),
    (6, b.day_of(["d_two", "s_one"])),
)
BEATS = ["d_three", "d_one", "d_two", "d_free", "d_alt", "t_one", "t_two", "s_one", "s_two", "nobody"]


def random_command(rng: random.Random, state: State, w: World) -> Command:
    roll = rng.random()
    here = counter(state, w)
    if roll < 0.3:
        return Next()
    if roll < 0.55:
        visit = here if here and rng.random() < 0.7 else rng.choice(BEATS)
        return Serve(visit, rng.choice(["c1", "c2", "zz"]), rng.choice(["r1", "r2", "r3", "zz"]))
    if roll < 0.7:
        return Trade(here if here and rng.random() < 0.7 else rng.choice(BEATS))
    if roll < 0.8:
        return Wait(rng.randint(0, 6))
    if roll < 0.92:
        return EndSlot()
    return WaitFor(rng.choice(["tue", "wed", "thu", "fri", "ghost", "nobody"]))


def play(seed: int, steps: int) -> tuple[World, list[Command], list[Step]]:
    """(world, log of accepted commands, every step tried)."""
    w = b.world(DAYS)
    rng = random.Random(seed)
    state = new_game(seed, w)
    log: list[Command] = []
    trace: list[Step] = []
    for _ in range(steps):
        command = random_command(rng, state, w)
        before = state
        try:
            state = apply(state, command, w)
        except Refused as refused:
            trace.append((before, command, refused.reason))
            continue
        log.append(command)
        trace.append((before, command, state))
    return w, log, trace


@pytest.mark.parametrize("seed", range(30))
def test_replay_reproduces_live_play(seed: int) -> None:
    _, log, trace = play(seed, 70)
    final = [t[2] for t in trace if isinstance(t[2], State)]
    assert final, "the random play never got a command accepted"
    assert replay(seed, log, b.world(DAYS)) == final[-1]


def test_random_play_reaches_every_kind_of_command() -> None:
    kinds: set[str] = set()
    for seed in range(30):
        kinds |= {type(t[1]).__name__ for t in play(seed, 70)[2] if isinstance(t[2], State)}
    assert kinds == {"Next", "Serve", "Trade", "Wait", "EndSlot", "WaitFor"}


def test_random_play_meets_each_refusal_the_contract_lists() -> None:
    codes: set[str] = set()
    for seed in range(30):
        codes |= {t[2] for t in play(seed, 70)[2] if isinstance(t[2], str)}
    assert {"nothing_here", "not_here", "fizzled", "unknown_condition", "unknown_remedy", "slot_closed",
            "not_enough_hours", "played_day_between", "no_such_day", "unknown_target", "bad_hours"} <= codes


@pytest.mark.parametrize("seed", range(30))
def test_a_refused_command_changes_nothing_and_refuses_the_same_way_again(seed: int) -> None:
    w, _, trace = play(seed, 70)
    for before, command, outcome in trace:
        if isinstance(outcome, str):
            snapshot = repr(before)
            with pytest.raises(Refused) as caught:
                apply(before, command, w)
            assert caught.value.reason == outcome
            assert repr(before) == snapshot


@pytest.mark.parametrize("seed", range(30))
def test_replay_of_a_log_ending_in_a_refused_command_refuses(seed: int) -> None:
    _, log, trace = play(seed, 70)
    first = next(i for i, t in enumerate(trace) if isinstance(t[2], str))
    index = len([t for t in trace[:first] if isinstance(t[2], State)])
    _, command, code = trace[first]
    with pytest.raises(Refused) as caught:
        replay(seed, [*log[:index], command], b.world(DAYS))
    assert caught.value.reason == code


@pytest.mark.parametrize("seed", range(30))
def test_the_states_keep_their_invariants(seed: int) -> None:
    w, _, trace = play(seed, 70)
    for before, command, after in trace:
        if isinstance(after, str):
            continue
        assert after.turn == before.turn + 1
        assert all(o.due >= after.day for o in after.ledger)
        assert after.results[: len(before.results)] == before.results
        assert after.hours_left >= 0
        beats = _beats(w, after.day, after.slot)
        assert 0 <= after.beat <= len(beats)
        if (after.day, after.slot) != (before.day, before.slot):
            assert after.beat == 0
        else:
            assert after.beat >= before.beat
        if isinstance(command, (Serve, Trade, Wait, Next)):
            assert (after.day, after.slot) == (before.day, before.slot)


def _beats(w: World, day: int, slot: Slot) -> tuple[str, ...]:
    for played in w.content.days.played:
        if played.day == day:
            return played.beats[slot]
    return ()


@pytest.mark.parametrize("seed", range(30))
def test_preview_agrees_with_apply_whenever_the_wait_is_accepted(seed: int) -> None:
    w, _, trace = play(seed, 70)
    for before, command, after in trace:
        if isinstance(command, WaitFor) and not isinstance(after, str):
            preview = preview_wait(before, w, command.target)
            assert preview.arrives.day == after.day
            assert [d.day for d in preview.days] == list(range(before.day, after.day))


def test_the_same_seed_and_log_give_the_same_state_every_time() -> None:
    w = b.world(DAYS)
    log = [Serve("d_three", "c1", "r2"), Next(), Trade("t_one"), EndSlot(), WaitFor("tue")]
    assert replay(4, log, w) == replay(4, log, b.world(DAYS))


def test_a_directed_save_replays_to_the_same_ledger_and_results() -> None:
    log = [Serve("d_three", "c1", "r2"), Next(), Trade("t_one"), Next(), EndSlot(), Next(), WaitFor("tue")]
    state = replay(7, log, b.world(DAYS))
    w = b.world(DAYS)
    live = new_game(7, w)
    for command in log:
        live = apply(live, command, w)
    assert state == live
    assert dict(state.results)["d_three"] == "worse_a" and ("t_one", "traded") in state.results
