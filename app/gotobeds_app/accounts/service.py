"""Accounts on Postgres (interface.py has the contract). A session token is random and stored only as its sha256; a
transfer code only as its keyed hash (codes.py). A failover error is not swallowed: it leaves as AccountsUnavailable
with the error as its cause, so the request's route class can replay it or answer 503 (db/failover.py)."""

import hashlib
import logging
import secrets
from datetime import timedelta

from sqlalchemy import Connection, Engine

from .. import logs
from ..clock import Clock
from ..db import accounts as rows
from ..db import codes as code_rows
from ..db import failover, unit
from ..db import saves as save_rows
from ..saves.interface import MAX_SAVES
from . import codes, limits
from .interface import (CODE_TTL_S, PRUNE_AFTER_S, PRUNE_BATCH, AccountsUnavailable, BadCode, Joined, JoinPreview,
                        JoinRefused, NewAccount, NewCode)

log = logging.getLogger("gotobeds.accounts")
TRIES = 5   # fresh codes tried when one's hash is already stored


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _unavailable() -> AccountsUnavailable:
    return AccountsUnavailable()


class PgAccounts:
    def __init__(self, engine: Engine, clock: Clock, join_key: bytes = b"", rate_key: bytes = b"") -> None:
        self._engine = engine
        self._clock = clock
        self._key = join_key
        self._rate_key = rate_key

    def create(self, client: str | None = None) -> NewAccount:
        token = secrets.token_urlsafe(32)
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            now = self._clock()
            if client is not None:
                limits.take(conn, limits.NEW_ACCOUNT, limits.client_key(self._rate_key, client), now)
            pruned = rows.prune_unused(conn, now - timedelta(seconds=PRUNE_AFTER_S), PRUNE_BATCH)
            account_id = rows.create_account(conn, now)
            rows.insert_session(conn, account_id, token_hash(token), now)
        logs.info(log, "account.created", account=account_id, pruned=pruned)
        return NewAccount(account_id=account_id, token=token)

    def who(self, token: str) -> int | None:
        with failover.translating(_unavailable), unit.read(self._engine) as conn:
            return rows.account_of_session(conn, token_hash(token))

    def code(self, account_id: int) -> NewCode:
        now = self._clock()
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            for _ in range(TRIES):
                typed = codes.make()
                if code_rows.insert_code(conn, account_id, codes.digest(self._key, typed), now,
                                         now + timedelta(seconds=CODE_TTL_S)):
                    logs.info(log, "code.made", account=account_id)
                    return NewCode(code=codes.shown(typed), expires_in_s=CODE_TTL_S)
        raise RuntimeError("no free transfer code in %d tries" % TRIES)

    def join(self, token: str | None, code: str, client: str | None = None) -> Joined:
        if client is not None:
            with failover.translating(_unavailable), unit.begin(self._engine) as conn:
                limits.take(conn, limits.CODE_GUESS, limits.client_key(self._rate_key, client), self._clock())
        typed = codes.normal(code)
        if typed is None:
            raise BadCode()
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            joined = self._join(conn, token, codes.digest(self._key, typed))
        logs.info(log, "account.joined", account=joined.account_id, moved=joined.moved, new_session=joined.token is not None)
        return joined

    def preview(self, token: str | None, code: str, client: str | None = None) -> JoinPreview:
        raise NotImplementedError

    def _join(self, conn: Connection, token: str | None, code_hash: bytes) -> Joined:
        now = self._clock()
        there = code_rows.holder(conn, code_hash, now)
        if there is None:
            raise BadCode()
        here = None if token is None else rows.account_of_session(conn, token_hash(token))
        if here is None:
            fresh = secrets.token_urlsafe(32)
            rows.insert_session(conn, there, token_hash(fresh), now)
            code_rows.use(conn, code_hash)
            return Joined(account_id=there, moved=0, token=fresh)
        if here == there:
            code_rows.use(conn, code_hash)
            return Joined(account_id=there, moved=0, token=None)
        rows.lock_accounts(conn, {here, there})
        if save_rows.live_count(conn, here) + save_rows.live_count(conn, there) > MAX_SAVES:
            raise JoinRefused()
        moved = rows.move_saves(conn, here, there)
        rows.move_sessions(conn, here, there)
        rows.delete_account(conn, here)
        code_rows.use(conn, code_hash)
        return Joined(account_id=there, moved=moved, token=None)
