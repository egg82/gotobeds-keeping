"""Saves on Postgres (interface.py has the contract). A save's log grows only through `append`, which holds the save's
row for its whole transaction, so one request at a time writes it and the count it checks is the count it extends.

A failover error is not swallowed: it leaves as Unavailable("database") with the error as its cause, so the request's
route class can replay it or answer 503 (db/failover.py). `keep` is the exception: a snapshot a read leaves is a cache,
so it gives up on any database error rather than fail the read."""

import logging
import secrets
from collections.abc import Sequence

import psycopg
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from .. import logs
from ..clock import Clock
from ..db import accounts as account_rows
from ..db import failover, unit
from ..db.gate import Gate
from ..db import saves as rows
from ..db.checkpoints import CheckpointRecord
from ..db.places import PlaceRecord
from .interface import (MAX_COMMANDS, MAX_SAVES, Command, Count, Info, Json, LogFull, NotFound, Place, Snapshot, Stale, Stored,
                        TooManySaves, Unavailable)
from .rules import rules_digest

log = logging.getLogger("gotobeds.saves")
KEEP_LOCK_WAIT = "1ms"
"""How long `keep` waits on a lock a command holds before it gives up: in effect never."""
PEEK = 64
"""The most commands a load fetches before it knows whether it is long. An ordinary read's tail is empty or a command
or two, since each command leaves a checkpoint and each read that replays a snapshot at the log's end; a load with
more to fetch (a whole log, when neither can be used) is long and waits for `long_loads`."""


def _info(record: rows.SaveRecord) -> Info:
    return Info(save_id=record.id, number=record.number, created_at=record.created_at, updated_at=record.updated_at,
                commands=record.commands)


def _unavailable() -> Unavailable:
    return Unavailable("database")


class PgSaves:
    def __init__(self, engine: Engine, clock: Clock, release: int, rules: str | None = None,
                 long_loads: Gate | None = None, *, format: int) -> None:
        """`rules` names the rules snapshots are made and read under; by default this build's (`rules_digest`).
        `long_loads` bounds the requests loading more than PEEK commands at once; None leaves them unbounded. `format`
        is the stored form a checkpoint is written at, and must be the engine's FORMAT for any store real state goes
        through: a read runs the upgrade chain from it."""
        self._engine = engine
        self._long_loads = long_loads
        self._clock = clock
        self._release = release
        self._rules = rules_digest() if rules is None else rules
        self._format = format

    def create(self, account_id: int) -> Info:
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            if not account_rows.lock_accounts(conn, {account_id}):
                raise NotFound()
            if rows.live_count(conn, account_id) >= MAX_SAVES:
                raise TooManySaves()
            record = rows.insert_save(conn, account_id, secrets.randbits(63), self._clock(), self._release)
        logs.info(log, "save.created", account=account_id, save=record.id)
        return _info(record)

    def list(self, account_id: int) -> list[Info]:
        with failover.translating(_unavailable), unit.read(self._engine) as conn:
            return [_info(r) for r in rows.of_account(conn, account_id)]

    def load(self, account_id: int, save_id: int, whole: bool = False, cached: bool = True) -> Stored:
        record, commands, snap, place = self._read(account_id, save_id, None if whole else self._rules, cached)
        if snap is not None and snap.position > record.commands:
            record, commands, snap, place = self._read(account_id, save_id, None, cached)
        if record.release > self._release:
            raise self._newer(save_id, record.release)
        return Stored(info=_info(record), seed=record.seed, tail=tuple(Command(c.kind, c.payload) for c in commands),
                      snapshot=None if snap is None else Snapshot(snap.position, snap.state, snap.format),
                      place=None if place is None else Place(place.position, place.showing, place.place))

    def _newer(self, save_id: int, stored: int) -> Unavailable:
        logs.warning(log, "save.refused", save=save_id, stored_release=stored, release=self._release, reason="newer_build")
        return Unavailable("newer_build")

    def _read(self, account_id: int, save_id: int, rules: str | None, cached: bool) -> rows.Loaded:
        """The save, where it starts under `rules` (its snapshot unless not `cached`, else its checkpoint; none when
        None) and its commands from there. A start past the log is a defect `load` reads around, from the seed. A load
        with more than PEEK commands to fetch holds a permit of `long_loads` for the rest of its request, and waits for
        one holding no connection. NotFound; Unavailable("busy") when no permit came."""
        found = self._fetch(account_id, save_id, rules, cached, PEEK)
        record, _, snap, _ = found
        if record.commands - (0 if snap is None else snap.position) <= PEEK:
            return found
        logs.info(log, "save.long_load", save=save_id, commands=record.commands, snapshot=snap is not None)
        if self._long_loads is not None and not unit.apart(self._long_loads):
            logs.warning(log, "save.long_load_refused", save=save_id, commands=record.commands)
            raise Unavailable("busy")
        return self._fetch(account_id, save_id, rules, cached, None)

    def _fetch(self, account_id: int, save_id: int, rules: str | None, cached: bool, limit: int | None) -> rows.Loaded:
        with failover.translating(_unavailable), unit.read(self._engine) as conn:
            found = rows.with_commands(conn, account_id, save_id, rules, limit, cached)
        if found is None:
            raise NotFound()
        return found

    def append(self, account_id: int, save_id: int, after: int, commands: Sequence[Command], snapshot: Json | None = None,
               count: Count | None = None, place: Place | None = None) -> Info:
        if not commands:
            raise ValueError("append takes at least one command")
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            locked = rows.lock(conn, account_id, save_id)
            if locked is None:
                raise NotFound()
            held = locked.record
            if held.release > self._release:
                raise self._newer(save_id, held.release)
            if held.commands != after:
                raise Stale(held.commands)
            if held.commands + len(commands) > MAX_COMMANDS:
                logs.warning(log, "save.log_full", account=account_id, save=save_id, commands=held.commands,
                             added=len(commands))
                raise LogFull()
            previous, now = locked.last_at, self._clock()
            if count is not None:
                count(conn, now)
            record = rows.append(conn, held, [rows.CommandRecord(c.kind, c.payload) for c in commands],
                                 now, self._release,
                                 None if snapshot is None else CheckpointRecord(self._format, self._rules, snapshot),
                                 None if place is None else PlaceRecord(place.position, place.showing, place.fields))
        logs.info(log, "save.appended", account=account_id, save=save_id, added=len(commands), commands=record.commands)
        for i, c in enumerate(commands):
            since = (now - previous).total_seconds() if previous is not None else None
            logs.info(log, "save.command", save=save_id, position=held.commands + i, kind=c.kind, beat=c.beat, seconds_since=since)
            previous = now
        return _info(record)

    def keep(self, account_id: int, save_id: int, snapshot: Snapshot) -> None:
        try:
            with failover.untracked(), unit.begin(self._engine) as conn:
                conn.execute(text(f"SET LOCAL lock_timeout = '{KEEP_LOCK_WAIT}'"))
                kept = rows.keep_snapshot(conn, account_id, save_id, self._release, self._rules,
                                          rows.SnapshotRecord(snapshot.position, snapshot.state))
        except (DBAPIError, psycopg.Error) as ex:
            failure = failover.classify(ex)
            cause = ex.orig if isinstance(ex, DBAPIError) else ex
            logs.warning(log, "save.snapshot_not_kept", save=save_id, position=snapshot.position,
                         kind="other" if failure is None else failure.kind, sqlstate=getattr(cause, "sqlstate", None) or "")
            return
        logs.info(log, "save.snapshot_kept", save=save_id, position=snapshot.position, written=kept)

    def delete(self, account_id: int, save_id: int) -> None:
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            gone = rows.delete_save(conn, account_id, save_id)
        if not gone:
            raise NotFound()
        logs.info(log, "save.deleted", account=account_id, save=save_id)
