"""Helpers for the store-level tests, where the store sees a walk's commands and states as opaque data."""
from gotobeds_app import engine
from gotobeds_app.saves.interface import Command, Json, Saves, Stored
from tests.snapshot_contract.runs import Walk


def wire(w: Walk, k: int) -> Json:
    wired = engine.state_to_wire(w.states[k])
    assert isinstance(wired, dict)
    return wired


def commands(w: Walk, start: int, end: int) -> list[Command]:
    return [Command(*engine.to_wire(c)) for c in w.log[start:end]]


def grow(saves: Saves, account: int, save: int, w: Walk, start: int, end: int, snapshot: bool = True) -> int:
    """Appends the walk's commands from `start` to `end`, with the state after them as the snapshot; the new length."""
    saves.append(account, save, start, commands(w, start, end), wire(w, end) if snapshot else None)
    return end


def check_served(stored: Stored, w: Walk) -> None:
    """The log after the snapshot (all of it when there is none) is what was written, and a snapshot, when there is one,
    is at most the log's length and is the state after the log's first `position` commands."""
    start = 0 if stored.snapshot is None else stored.snapshot.position
    assert [(c.kind, c.payload) for c in stored.tail] == [engine.to_wire(c) for c in w.log[start:stored.info.commands]]
    if stored.snapshot is not None:
        assert 0 < stored.snapshot.position <= stored.info.commands
        assert stored.snapshot.state == wire(w, stored.snapshot.position)
