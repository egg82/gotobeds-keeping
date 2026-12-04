"""The pre-rollout save check (api/save_check.py) over a real database: it judges what a read would do with each save,
counts a newer release's saves apart, writes nothing and logs no payload."""
from gotobeds_app import engine
import logging
from collections.abc import Callable, Iterator

import psycopg
from psycopg.conninfo import make_conninfo
import pytest
from sqlalchemy import text

from gotobeds_app.api import save_check
from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import read_only
from gotobeds_app.saves.service import PgSaves
from gotobeds_app.services import Services
from tests.pg import StepClock
from tests.saves_contract.world import World, cmd, pg_world

SECRET = "Quillwort Ledger"
BROKEN = cmd("serve", visit="nobody_here", remedy="x", condition="y")
TABLES = ("saves", "save_commands", "save_snapshots", "save_checkpoints", "save_places", "accounts")


@pytest.fixture
def pg(db_url: str) -> Iterator[World]:
    closers: list[Callable[[], None]] = []
    yield pg_world(db_url, StepClock(), closers)
    for close in closers:
        close()


def run(url: str, release: int, caplog: pytest.LogCaptureFixture) -> tuple[bool, list[dict[str, object]]]:
    """Whether the check passed at `release`, and its log lines' fields."""
    db = read_only(url)
    caplog.set_level(logging.INFO)
    caplog.clear()
    try:
        with db.connect() as conn:
            listed = rows.every(conn)
        passed = save_check.check(Services(saves=PgSaves(db, StepClock(), release, format=engine.FORMAT)), listed, release)
    finally:
        db.dispose()
    return passed, [{"event": r.getMessage(), **getattr(r, "fields", {})} for r in caplog.records
                    if r.getMessage().startswith("saves.check")]


def test_a_set_of_good_saves_passes_and_says_so(pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    pg.saves.create(account)
    played = pg.saves.create(account)
    pg.saves.append(account, played.save_id, 0, [cmd("end_slot")])
    passed, lines = run(db_url, 1, caplog)
    assert passed
    assert [(ln["event"], ln.get("outcome")) for ln in lines] == [("saves.check", "ok"), ("saves.check", "ok"),
                                                                  ("saves.check.done", None)]
    assert (lines[1]["save"], lines[1]["position"], lines[1]["commands"]) == (played.save_id, 1, 1)
    done = lines[-1]
    assert (done["total"], done["ok"], done["failed"], done["newer"]) == (2, 2, 0, 0)


def test_a_save_whose_log_the_rules_refuse_fails_the_check_with_its_position_and_reason(
        pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    pg.saves.create(account)
    broken = pg.saves.create(account)
    pg.saves.append(account, broken.save_id, 0, [BROKEN])
    passed, lines = run(db_url, 1, caplog)
    assert not passed
    [bad] = [ln for ln in lines if ln.get("outcome") != "ok" and ln["event"] == "saves.check"]
    assert (bad["save"], bad["outcome"], bad["position"], bad["reason"]) == (broken.save_id, "refused", 0, "not_here")
    assert (lines[-1]["ok"], lines[-1]["failed"]) == (1, 1)


def test_a_stored_command_that_no_longer_decodes_is_unreadable(pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    save = pg.saves.create(account)
    pg.saves.append(account, save.save_id, 0, [cmd("retired_kind")])
    passed, lines = run(db_url, 1, caplog)
    assert not passed
    assert (lines[0]["outcome"], lines[0]["reason"]) == ("unreadable", "unknown_command")


def test_a_save_from_a_newer_release_is_counted_apart_and_does_not_fail_the_check(
        pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    newer = pg.saves.create(account)
    pg.make_saves(5).append(account, newer.save_id, 0, [BROKEN])
    passed, lines = run(db_url, 1, caplog)
    assert passed
    assert [ln["event"] for ln in lines] == ["saves.check.done"]
    assert (lines[0]["total"], lines[0]["ok"], lines[0]["failed"], lines[0]["newer"]) == (1, 0, 0, 1)
    passed, lines = run(db_url, 5, caplog)
    assert not passed and lines[0]["outcome"] == "refused"


def test_an_unexpected_failure_logs_its_class_name_and_never_its_message(
        pg: World, db_url: str, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch):
    account = pg.accounts.create().account_id
    pg.saves.create(account)

    def boom(*_: object) -> object:
        raise KeyError(SECRET)

    monkeypatch.setattr(save_check, "summary_of", boom)
    passed, lines = run(db_url, 1, caplog)
    assert not passed and (lines[0]["outcome"], lines[0]["reason"]) == ("error", "KeyError")
    assert SECRET not in caplog.text


def test_no_line_carries_a_payload_or_a_name_a_player_typed(pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    good, bad = pg.saves.create(account), pg.saves.create(account)
    pg.saves.append(account, good.save_id, 0, [cmd("name", name=SECRET, gender="woman", introduce=False)])
    pg.saves.append(account, bad.save_id, 0, [cmd("serve", visit=SECRET, remedy=SECRET, condition=SECRET)])
    run(db_url, 1, caplog)
    assert [r for r in caplog.records if r.getMessage().startswith("saves.check")]
    assert SECRET not in caplog.text and "Quillwort" not in caplog.text


def snapshot_of_rows(url: str) -> dict[str, list[tuple[object, ...]]]:
    with psycopg.connect(url) as conn:
        return {t: sorted(conn.execute(f"SELECT * FROM {t}").fetchall(), key=repr) for t in TABLES}


def test_the_check_changes_no_row_even_for_a_save_whose_read_would_leave_a_snapshot(
        pg: World, db_url: str, caplog: pytest.LogCaptureFixture):
    account = pg.accounts.create().account_id
    save = pg.saves.create(account)
    pg.saves.append(account, save.save_id, 0, [cmd("end_slot")])    # no checkpoint and no snapshot
    before = snapshot_of_rows(db_url)
    assert before["save_snapshots"] == before["save_checkpoints"] == []
    passed, _ = run(db_url, 1, caplog)
    assert passed and snapshot_of_rows(db_url) == before


def test_the_check_finds_the_primary_and_every_write_errors_in_the_database(db_url: str):
    engine = read_only(make_conninfo(db_url, target_session_attrs="read-write"))
    try:
        with engine.begin() as conn, pytest.raises(Exception, match="read-only"):
            conn.execute(text("UPDATE saves SET commands = 0"))
    finally:
        engine.dispose()


@pytest.mark.parametrize("release", [None, "0"])
def test_a_build_with_no_release_refuses_to_run_rather_than_pass_with_every_save_counted_newer(
        release: str | None, db_url: str, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATABASE_URL", db_url)
    if release is None:
        monkeypatch.delenv("BUILD_RELEASE", raising=False)
    else:
        monkeypatch.setenv("BUILD_RELEASE", release)
    assert save_check.main() == 2
