"""Snapshot contract: replay from a snapshot gives what replay from the seed gives, at every point of a log
(engine `replay(..., start=)`, `state_to_wire`, `state_from_wire`)."""
import json

import pytest

from gotobeds_app import engine
from tests.snapshot_contract.runs import WALK_CASES, WALKS, Walk, walk, world

IDS = [f"{seed}-{player}-{day}" for seed, player, day in WALKS]


def snapshot_at(w: Walk, k: int) -> engine.State:
    """What a store keeps after the first k commands: the wire, through JSON, read back."""
    return engine.state_from_wire(json.loads(json.dumps(engine.state_to_wire(w.states[k]))))


def cut(w: Walk, at: str) -> int:
    """Where in the walk's log a case cuts it: the start, a third of the way, half way, one before the end, the end."""
    n = len(w.log)
    return {"start": 0, "first": 1, "third": n // 3, "half": n // 2, "last_but_one": n - 1, "end": n}[at]


@pytest.mark.parametrize("at", ["start", "half", "end"])
@pytest.mark.parametrize("spec", WALK_CASES, ids=IDS)
def test_the_walk_replays_from_its_seed_to_the_states_it_was_played_through(spec: tuple[int, str, int], at: str):
    w = walk(*spec)
    k = cut(w, at)
    assert engine.replay(w.seed, w.log[:k], world()) == w.states[k]


@pytest.mark.parametrize("spec", WALK_CASES, ids=IDS)
def test_from_a_snapshot_at_any_point_the_next_commands_give_the_states_of_the_full_replay(spec: tuple[int, str, int]):
    w = walk(*spec)
    for k in range(0, len(w.log) + 1, 1 + len(w.log) // 20):
        start = snapshot_at(w, k)
        for ahead in (0, 1, 3):
            end = min(k + ahead, len(w.log))
            assert engine.replay(w.seed, w.log[k:end], world(), start) == w.states[end]


@pytest.mark.parametrize("at", ["start", "first", "third", "half", "last_but_one", "end"])
@pytest.mark.parametrize("spec", WALK_CASES, ids=IDS)
def test_from_a_snapshot_the_rest_of_the_log_gives_the_final_state(spec: tuple[int, str, int], at: str):
    w = walk(*spec)
    k = cut(w, at)
    assert engine.replay(w.seed, w.log[k:], world(), snapshot_at(w, k)) == w.states[-1]


@pytest.mark.parametrize("spec", WALK_CASES, ids=IDS)
def test_a_command_the_rules_refuse_is_refused_the_same_from_a_snapshot(spec: tuple[int, str, int]):
    w = walk(*spec)
    for k in range(0, len(w.log), 1 + len(w.log) // 25):
        refusals: list[str] = []
        for source in (w.states[k], snapshot_at(w, k)):
            with pytest.raises(engine.Refused) as refused:
                engine.apply(source, engine.Wait(99), world())
            refusals.append(refused.value.reason)
        assert refusals[0] == refusals[1]
        with pytest.raises(engine.Refused):
            engine.replay(w.seed, [engine.Wait(99)], world(), snapshot_at(w, k))


def test_a_log_continued_from_a_snapshot_is_refused_where_the_whole_log_is():
    w = walk(*WALKS[1])
    bad = (*w.log[:20], engine.Wait(99))
    with pytest.raises(engine.Refused) as whole:
        engine.replay(w.seed, bad, world())
    with pytest.raises(engine.Refused) as from_snapshot:
        engine.replay(w.seed, bad[10:], world(), snapshot_at(w, 10))
    assert from_snapshot.value.reason == whole.value.reason


def test_replaying_nothing_from_a_snapshot_is_the_snapshot_and_changes_nothing():
    w = walk(*WALKS[1])
    start = snapshot_at(w, 30)
    assert engine.replay(w.seed, [], world(), start) == w.states[30]
    assert start == w.states[30]


def test_a_snapshot_state_is_not_changed_by_replaying_from_it():
    w = walk(*WALKS[1])
    wire = json.loads(json.dumps(engine.state_to_wire(w.states[30])))
    engine.replay(w.seed, w.log[30:], world(), engine.state_from_wire(wire))
    assert wire == json.loads(json.dumps(engine.state_to_wire(w.states[30])))
