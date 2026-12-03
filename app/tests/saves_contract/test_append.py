"""Saves contract: append is atomic, forward-only and guarded by `after`."""
import threading
from typing import Any

import psycopg
import pytest

from gotobeds_app.saves.interface import MAX_COMMANDS, Command, LogFull, Saves, Stale
from tests.saves_contract.world import World, cmd


def kinds(saves: Saves, account: int, save: int) -> list[str]:
    return [c.kind for c in saves.load(account, save).tail]


def test_append_adds_commands_in_order_and_reports_the_new_length(world: World):
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    assert world.saves.append(a, s, 0, [cmd("a"), cmd("b")]).commands == 2
    assert world.saves.append(a, s, 2, [cmd("c")]).commands == 3
    assert kinds(world.saves, a, s) == ["a", "b", "c"]


def test_a_stale_after_is_refused_with_the_current_count_and_writes_nothing(world: World):
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    world.saves.append(a, s, 0, [cmd("a"), cmd("b")])
    world.clock.advance(30)
    for wrong in (0, 1, 3, 99):
        with pytest.raises(Stale) as err:
            world.saves.append(a, s, wrong, [cmd("late")])
        assert err.value.commands == 2
    loaded = world.saves.load(a, s)
    assert [c.kind for c in loaded.tail] == ["a", "b"]
    assert loaded.info.updated_at < world.clock()


def test_at_least_one_command_is_required_and_the_log_is_left_alone(world: World):
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    world.saves.append(a, s, 0, [cmd("a")])
    with pytest.raises(Exception) as err:
        world.saves.append(a, s, 1, [])
    assert not isinstance(err.value, Stale)
    assert kinds(world.saves, a, s) == ["a"]


def test_a_batch_that_cannot_be_stored_writes_none_of_it(world: World):
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    world.saves.append(a, s, 0, [cmd("a")])
    with pytest.raises(Exception):
        world.saves.append(a, s, 1, [cmd("fine"), Command("bad", {"x": object()}), cmd("fine-too")])
    loaded = world.saves.load(a, s)
    assert [c.kind for c in loaded.tail] == ["a"]
    assert loaded.info.commands == 1
    world.saves.append(a, s, 1, [cmd("b")])
    assert kinds(world.saves, a, s) == ["a", "b"]


def test_two_appends_with_the_same_after_let_exactly_one_win(world: World):
    a = world.accounts.create().account_id
    for round_ in range(4):
        s = world.saves.create(a).save_id
        writers = [world.make_saves(1), world.make_saves(1)]
        gate = threading.Barrier(2)
        outcomes: list[Any] = [None, None]

        def run(i: int) -> None:
            gate.wait()
            try:
                outcomes[i] = writers[i].append(a, s, 0, [cmd(f"w{i}", n=n) for n in range(3)])
            except Stale as stale:
                outcomes[i] = stale

        threads = [threading.Thread(target=run, args=(i,)) for i in (0, 1)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=3)
        wins = [i for i, o in enumerate(outcomes) if not isinstance(o, (Stale, type(None)))]
        losses = [o for o in outcomes if isinstance(o, Stale)]
        assert len(wins) == 1 and len(losses) == 1, (round_, outcomes)
        assert losses[0].commands == 3
        assert kinds(world.saves, a, s) == [f"w{wins[0]}"] * 3
        world.saves.delete(a, s)


def test_concurrent_creates_at_the_edge_of_the_cap_never_pass_it(world: World):
    a = world.accounts.create().account_id
    for _ in range(3):
        world.saves.create(a)
    gate = threading.Barrier(3)
    made: list[object] = []

    def run() -> None:
        saves = world.make_saves(1)
        gate.wait()
        try:
            made.append(saves.create(a))
        except Exception:
            pass

    threads = [threading.Thread(target=run) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=3)
    assert len(world.saves.list(a)) == 5
    assert len(made) == 2


def _fill(world: World, account: int, save: int, n: int) -> None:
    """The save's empty log grown to `n` commands of kind "go": in one SQL statement on Postgres, where an append of
    that many rows is too slow for a test."""
    if world.url is None:
        world.saves.append(account, save, 0, [cmd("go")] * n)
        return
    with psycopg.connect(world.url, autocommit=True) as conn:
        conn.execute("INSERT INTO save_commands (save_id, position, kind, payload) "
                     "SELECT %(s)s, g, 'go', '{}'::jsonb FROM generate_series(0, %(n)s - 1) AS g", {"s": save, "n": n})
        conn.execute("UPDATE saves SET commands = %(n)s WHERE id = %(s)s", {"s": save, "n": n})


def test_a_log_at_its_cap_refuses_another_command_and_is_left_alone(world: World):
    a = world.accounts.create().account_id
    s = world.saves.create(a).save_id
    _fill(world, a, s, MAX_COMMANDS - 1)
    with pytest.raises(LogFull):
        world.saves.append(a, s, MAX_COMMANDS - 1, [cmd("over"), cmd("over")])
    assert world.saves.load(a, s).info.commands == MAX_COMMANDS - 1
    assert world.saves.append(a, s, MAX_COMMANDS - 1, [cmd("last")]).commands == MAX_COMMANDS
    with pytest.raises(LogFull):
        world.saves.append(a, s, MAX_COMMANDS, [cmd("past")])
    loaded = world.saves.load(a, s)
    assert (loaded.info.commands, len(loaded.tail), loaded.tail[-1].kind) == (MAX_COMMANDS, MAX_COMMANDS, "last")
