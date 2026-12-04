"""The save check reads each save as a read does, from its checkpoint through the upgrade chain and then the commands
after it, and fails a save whose read had to pass over its checkpoint for the whole log, even when that log replays."""
from collections.abc import Callable, Iterator
from dataclasses import replace

import psycopg
import pytest

from gotobeds_app import engine
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.engine.stored.upgrades import Step
from gotobeds_app.saves.interface import Command, Snapshot
from gotobeds_app.services import shipped
from tests.pg import StepClock
from tests.saves_contract.test_check import BROKEN, run
from tests.saves_contract.world import World, cmd, pg_world

WAIT = cmd("wait", hours=1)


@pytest.fixture
def pg(db_url: str) -> Iterator[World]:
    closers: list[Callable[[], None]] = []
    yield pg_world(db_url, StepClock(), closers)
    for close in closers:
        close()


def _played(world: World, log: list[engine.Command],
            cut: Callable[[engine.State], engine.State] = lambda s: s) -> tuple[int, int]:
    """A save, by account and id, whose log is `log`, its checkpoint at the log's end the state the log gives with `cut`
    applied."""
    account = world.accounts.create().account_id
    save = world.saves.create(account).save_id
    state = engine.new_game(world.saves.load(account, save).seed, shipped().world())
    for command in log:
        state = engine.apply(state, command, shipped().world())
    world.saves.append(account, save, 0, [Command(*engine.to_wire(c)) for c in log], snapshot=engine.state_to_wire(cut(state)))
    return account, save


def _bad(lines: list[dict[str, object]]) -> list[tuple[object, ...]]:
    return [(ln["save"], ln["outcome"], ln["position"], ln["format"], ln["reason"], ln["cause"]) for ln in lines
            if ln["event"] == "saves.check" and ln["outcome"] != "ok"]


def test_a_save_whose_log_no_longer_replays_passes_from_its_checkpoint(pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    """What 2026-12-03's rules change did to two live saves: the log's command is refused now, the checkpoint stands."""
    _, save = _played(pg, [engine.Wait(1)])
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("UPDATE save_commands SET kind = %s, payload = %s::jsonb", (BROKEN.kind, '{"visit": "nobody_here", '
                     '"remedy": "x", "condition": "y"}'))
    passed, lines = run(db_url, 1, caplog)
    assert passed, lines
    [line] = [ln for ln in lines if ln["event"] == "saves.check"]
    assert (line["save"], line["outcome"], line["position"], line["format"]) == (save, "ok", 1, engine.FORMAT)
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("DELETE FROM save_checkpoints")
    passed, lines = run(db_url, 1, caplog)
    assert not passed and _bad(lines) == [(save, "refused", 0, None, "not_here", None)]


def test_a_checkpoint_this_build_cannot_read_fails_though_its_log_replays(pg: World, db_url: str,
                                                                        caplog: pytest.LogCaptureFixture):
    _, save = _played(pg, [engine.Wait(1)])
    assert run(db_url, 1, caplog)[0]
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("UPDATE save_checkpoints SET format = %s", (engine.FORMAT + 1,))
    passed, lines = run(db_url, 1, caplog)
    assert not passed and _bad(lines) == [(save, "fallback", 1, engine.FORMAT + 1, "snapshot_unread",
                                           f"FORMAT {engine.FORMAT + 1} is outside 1..{engine.FORMAT}")]


def test_commands_after_a_checkpoint_that_the_rules_refuse_fail_though_the_whole_log_replays(
        pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    """The line names the refused command's own position (2, the second after the checkpoint at 1) and the rules' code."""
    account, save = _played(pg, [engine.Wait(1)], cut=lambda s: replace(s, hours_left=1))
    pg.saves.append(account, save, 1, [WAIT, WAIT])
    passed, lines = run(db_url, 1, caplog)
    assert not passed and _bad(lines) == [(save, "fallback", 2, engine.FORMAT, "tail_refused", "not_enough_hours")]


def test_the_check_never_starts_from_a_snapshot_another_pods_read_left(pg: World, db_url: str,
                                                                       caplog: pytest.LogCaptureFixture):
    """After one pod's read passed over the checkpoint and kept a snapshot under these rules, the next pod's check still
    judges the checkpoint. The control: an ordinary read starts from that snapshot, which would hide the fallback."""
    account, save = _played(pg, [engine.Wait(1)])
    stored = pg.saves.load(account, save).snapshot
    assert stored is not None
    pg.saves.keep(account, save, Snapshot(1, stored.state))
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("UPDATE save_checkpoints SET format = %s", (engine.FORMAT + 1,))
    start = pg.saves.load(account, save).snapshot
    assert start is not None and (start.position, start.format) == (1, None)
    passed, lines = run(db_url, 1, caplog)
    assert not passed and [b[:5] for b in _bad(lines)] == [(save, "fallback", 1, engine.FORMAT + 1, "snapshot_unread")]


def test_a_missing_step_is_named_by_its_formats(pg: World, db_url: str, caplog: pytest.LogCaptureFixture,
                                                monkeypatch: pytest.MonkeyPatch):
    _, save = _played(pg, [engine.Wait(1)])
    monkeypatch.setattr(upgrades, "FORMAT", engine.FORMAT + 1)
    monkeypatch.setattr(upgrades, "UPGRADES", {})
    passed, lines = run(db_url, 1, caplog)
    assert not passed and _bad(lines) == [(save, "fallback", 1, engine.FORMAT, "snapshot_unread",
                                           f"no step for FORMAT {engine.FORMAT}->{engine.FORMAT + 1}")]
    monkeypatch.setattr(upgrades, "UPGRADES", {engine.FORMAT: Step(dict)})
    assert run(db_url, 1, caplog)[0]
