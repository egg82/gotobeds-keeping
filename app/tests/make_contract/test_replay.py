"""A save is its seed plus the log: random play with the new commands replays to the same state, refusals change
nothing, and stock keeps its invariants."""
import random

from gotobeds_app.engine import (Command, EndSlot, HandOver, Make, Next, Refused, Serve, State, Trade, Wait, World, apply, counter,
                                 from_wire, replay, to_wire)

from tests.make_contract import build as mb
from tests.visits_contract import build as vb

RECIPES = ("r_tonic", "r_late", "r_kept", "r_bighours", "r_salt9", "nobody")
VISITS = ("d_owe", "d_owe_b", "d_plain", "d_undiag", "t_a", "t_b", "d_nodue", "nobody")


def random_command(rng: random.Random, state: State, w: World) -> Command:
    roll = rng.random()
    here = counter(state, w) or "nobody"
    visit = here if rng.random() < 0.7 else rng.choice(VISITS)
    if roll < 0.25:
        return Make(rng.choice(RECIPES))
    if roll < 0.4:
        return HandOver(visit if rng.random() < 0.5 else rng.choice(VISITS))
    if roll < 0.55:
        return Trade(visit)
    if roll < 0.7:
        return Serve(visit, rng.choice(["c1", "c2"]), rng.choice(["r1", "r2", "r3"]))
    if roll < 0.8:
        return Next()
    if roll < 0.9:
        return Wait(rng.randint(1, 3))
    return EndSlot()


def play(w: World, seed: int, steps: int) -> tuple[State, list[Command], int]:
    rng = random.Random(seed)
    state, log, refused = vb.start(w, seed), list[Command](), 0
    for _ in range(steps):
        command = random_command(rng, state, w)
        try:
            nxt = apply(state, command, w)
        except Refused:
            refused += 1
            continue
        assert nxt.turn == state.turn + 1
        state = nxt
        log.append(command)
    return state, log, refused


def check_stock(state: State) -> None:
    assert list(state.stock) == sorted(state.stock)
    assert all(count > 0 for _, count in state.stock)
    assert len({k for k, _ in state.stock}) == len(state.stock)


def test_random_play_replays_exactly_and_keeps_stock_sound() -> None:
    w = mb.world({"tonic": 1, "moss": 2})
    kinds: set[str] = set()
    for seed in range(40):
        state, log, _ = play(w, seed, 80)
        kinds |= {to_wire(c)[0] for c in log}
        assert replay(seed, log, w) == state
        assert replay(seed, [from_wire(*to_wire(c)) for c in log], w) == state
        check_stock(state)
    assert {"make", "hand_over", "trade", "serve"} <= kinds  # the run exercised every new command


def test_random_play_hits_refusals_and_each_step_keeps_stock_sound() -> None:
    w = mb.world()
    rng = random.Random(7)
    state, refusals = vb.start(w), 0
    for _ in range(300):
        command = random_command(rng, state, w)
        try:
            state = apply(state, command, w)
        except Refused:
            refusals += 1
        check_stock(state)
    assert refusals > 20


def test_replay_of_a_log_with_a_refusal_in_it_is_refused() -> None:
    w = mb.world()
    try:
        replay(1, [Make("r_tonic"), Make("r_tonic")], w)
    except Refused as refused:
        assert refused.reason == "not_in_stock"
    else:
        raise AssertionError("replay accepted a refused command")


def test_replay_reproduces_a_make_trade_serve_hand_over_session() -> None:
    w = mb.world()
    log = [Make("r_tonic"), Serve("d_owe", "c1", "r1"), HandOver("d_owe")]
    state = replay(3, log, w)
    assert state.held("tonic") == 1 and state.held("draught") == 1 and state.turn == 3
    assert state.results == (("d_owe", "cured_a"),)
