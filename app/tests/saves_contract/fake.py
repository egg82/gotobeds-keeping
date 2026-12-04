"""An in-memory Saves and Accounts that honour the interfaces' docstrings. The contract tests run against it as well as
against Postgres, so a test that cannot fail shows up as a mutant of this file that stays green."""
import json
import secrets
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from gotobeds_app.accounts.interface import (CODE_TTL_S, CODES_PER_ACCOUNT, BadCode, Joined, JoinPreview, JoinRefused,
                                          NewAccount, NewCode, RateLimited)
from gotobeds_app.clock import Clock
from gotobeds_app.saves.interface import (MAX_COMMANDS, MAX_SAVES, Command, Count, Info, Json, LogFull, NotFound, Place,
                                          Snapshot, Stale, Stored, TooManySaves, Unavailable)

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


@dataclass
class Rec:
    account: int
    seed: int
    created: datetime
    updated: datetime
    release: int = 0
    number: int = 0
    commands: list[Command] = field(default_factory=list[Command])


@dataclass
class Code:
    account: int
    expires: float


@dataclass
class Store:
    lock: threading.RLock = field(default_factory=threading.RLock)
    saves: dict[int, Rec] = field(default_factory=dict[int, Rec])
    sessions: dict[str, int] = field(default_factory=dict[str, int])
    codes: dict[str, Code] = field(default_factory=dict[str, Code])
    accounts: int = 0
    next_save: int = 100
    numbers: dict[int, int] = field(default_factory=dict[int, int])
    code_makes: dict[int, int] = field(default_factory=dict[int, int])


def _next(s: Store, account_id: int) -> int:
    s.numbers[account_id] = s.numbers.get(account_id, 0) + 1
    return s.numbers[account_id]


class FakeSaves:
    def __init__(self, store: Store, clock: Clock, release: int) -> None:
        self.s, self.clock, self.release = store, clock, release

    def _info(self, sid: int) -> Info:
        r = self.s.saves[sid]
        return Info(sid, r.number, r.created, r.updated, len(r.commands))

    def _own(self, account_id: int, sid: int) -> Rec:
        r = self.s.saves.get(sid)
        if r is None or r.account != account_id:
            raise NotFound()
        return r

    def create(self, account_id: int) -> Info:
        with self.s.lock:
            if sum(r.account == account_id for r in self.s.saves.values()) >= MAX_SAVES:
                raise TooManySaves()
            sid, self.s.next_save = self.s.next_save, self.s.next_save + 7
            now = self.clock()
            self.s.saves[sid] = Rec(account_id, secrets.randbelow(2**63), now, now, number=_next(self.s, account_id))
            return self._info(sid)

    def list(self, account_id: int) -> list[Info]:
        with self.s.lock:
            return [self._info(i) for i, r in self.s.saves.items() if r.account == account_id]

    def load(self, account_id: int, save_id: int, whole: bool = False, cached: bool = True) -> Stored:
        with self.s.lock:
            r = self._own(account_id, save_id)
            if r.release > self.release:
                raise Unavailable("newer_build")
            return Stored(self._info(save_id), r.seed, tuple(r.commands))

    def append(self, account_id: int, save_id: int, after: int, commands: Sequence[Command], snapshot: Json | None = None,
               count: Count | None = None, place: Place | None = None) -> Info:
        """`count` is never run: it takes a database connection, and the fake has none (its accounts keep no limits)."""
        with self.s.lock:
            r = self._own(account_id, save_id)
            if r.release > self.release:
                raise Unavailable("newer_build")
            if not commands:
                raise ValueError("at least one command")
            if after != len(r.commands):
                raise Stale(len(r.commands))
            if after + len(commands) > MAX_COMMANDS:
                raise LogFull()
            for c in commands:
                json.dumps(c.payload)
            r.commands.extend(commands)
            r.updated, r.release = self.clock(), self.release
            return self._info(save_id)

    def keep(self, account_id: int, save_id: int, snapshot: Snapshot) -> None:
        """The fake keeps no snapshots."""

    def delete(self, account_id: int, save_id: int) -> None:
        with self.s.lock:
            self._own(account_id, save_id)
            del self.s.saves[save_id]


class FakeAccounts:
    def __init__(self, store: Store, clock: Clock) -> None:
        self.s, self.clock = store, clock

    def _session(self, account_id: int) -> str:
        token = secrets.token_urlsafe(24)
        self.s.sessions[token] = account_id
        return token

    def create(self, client: str | None = None) -> NewAccount:
        with self.s.lock:
            self.s.accounts += 1
            return NewAccount(self.s.accounts, self._session(self.s.accounts))

    def who(self, token: str) -> int | None:
        with self.s.lock:
            return self.s.sessions.get(token)

    def code(self, account_id: int) -> NewCode:
        with self.s.lock:
            self.s.code_makes[account_id] = self.s.code_makes.get(account_id, 0) + 1
            if self.s.code_makes[account_id] > CODES_PER_ACCOUNT:
                raise RateLimited("code_made", 1)
            self.s.codes = {k: v for k, v in self.s.codes.items() if v.account != account_id}
            raw = "".join(secrets.choice(ALPHABET) for _ in range(8))
            self.s.codes[raw] = Code(account_id, self.clock().timestamp() + CODE_TTL_S)
            return NewCode(f"{raw[:4]}-{raw[4:]}", CODE_TTL_S)

    def join(self, token: str | None, code: str, client: str | None = None) -> Joined:
        with self.s.lock:
            entry = self.s.codes.get("".join(ch for ch in code.upper() if ch.isalnum()))
            if entry is None or entry.expires < self.clock().timestamp():
                raise BadCode()
            target = entry.account
            old = self.s.sessions.get(token) if token else None
            mine = [i for i, r in self.s.saves.items() if r.account == old and old != target]
            if len(mine) + sum(r.account == target for r in self.s.saves.values()) > MAX_SAVES:
                raise JoinRefused()
            for i in sorted(mine, key=lambda i: self.s.saves[i].number):
                self.s.saves[i].account = target
                self.s.saves[i].number = _next(self.s, target)
            self.s.codes = {k: v for k, v in self.s.codes.items() if v is not entry}
            if old is None:
                return Joined(target, 0, self._session(target))
            self.s.sessions[token or ""] = target
            return Joined(target, len(mine), None)

    def preview(self, token: str | None, code: str, client: str | None = None) -> JoinPreview:
        with self.s.lock:
            entry = self.s.codes.get("".join(ch for ch in code.upper() if ch.isalnum()))
            if entry is None or entry.expires < self.clock().timestamp():
                raise BadCode()
            here = self.s.sessions.get(token) if token else None
            if here is not None and here != entry.account and (
                    sum(r.account == here for r in self.s.saves.values())
                    + sum(r.account == entry.account for r in self.s.saves.values()) > MAX_SAVES):
                raise JoinRefused()
            return JoinPreview(here, entry.account)

    def command_count(self, client: str) -> Count:
        """Counts nothing: the fake keeps no limits."""
        return lambda conn, now: None
