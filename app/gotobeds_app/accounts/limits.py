"""The mechanism of the limits in interface.py: a keyed hash names the client, and a try is counted in the tries table
(db/tries.py) under a lock per (kind, client), so every pod shares one count and a deploy forgets nothing. The same
write that adds a try trims its kind's rows past the kind's window: nothing else rotates the table. A daily limit
(`Daily`) keeps a count per client and UTC day instead of a row per try, one statement a try, run in the caller's own
transaction; a client's first try of a day trims its kind's days before yesterday. A failover error is not caught here;
it leaves with the transaction (db/failover.py)."""

import hashlib
import hmac
import ipaddress
import logging
import math
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import Connection

from .. import logs
from ..db import tries
from .interface import (ACCOUNT_WINDOW_S, ACCOUNTS_PER_CLIENT, CODE_WINDOW_S, CODES_PER_ACCOUNT, COMMANDS_PER_CLIENT,
                        GUESS_WINDOW_S, GUESSES_PER_CLIENT, RateLimited)

log = logging.getLogger("gotobeds.accounts")


@dataclass(frozen=True)
class Limit:
    kind: str
    n: int
    window: timedelta
    scope: str = "client"
    """What `who` names, for the log: "client" (a keyed address hash) or "account"."""


NEW_ACCOUNT = Limit("new_account", ACCOUNTS_PER_CLIENT, timedelta(seconds=ACCOUNT_WINDOW_S))
CODE_GUESS = Limit("code_guess", GUESSES_PER_CLIENT, timedelta(seconds=GUESS_WINDOW_S))
CODE_MADE = Limit("code_made", CODES_PER_ACCOUNT, timedelta(seconds=CODE_WINDOW_S), scope="account")


@dataclass(frozen=True)
class Daily:
    """At most `n` tries of `kind` per client in one UTC day."""
    kind: str
    n: int


COMMAND = Daily("command", COMMANDS_PER_CLIENT)


def account_key(account_id: int) -> bytes:
    """What an account is counted under: its id, which is no secret."""
    return str(account_id).encode()


def client_key(key: bytes, address: str) -> bytes:
    """The keyed hash a client is counted under. An IPv6 address counts as its /64, an IPv4-mapped one as the IPv4
    address, anything unparseable (an empty string included) as the text it came as."""
    return hmac.new(key, _client(address).encode(), hashlib.sha256).digest()


def _client(address: str) -> str:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip)


def take(conn: Connection, limit: Limit, who: bytes, now: datetime) -> None:
    """Counts one try of `limit.kind` by `who` in the caller's transaction, or raises RateLimited and adds nothing."""
    tries.hold(conn, limit.kind, who)
    tries.trim(conn, limit.kind, now - limit.window)
    found, oldest = tries.count(conn, limit.kind, who, now - limit.window)
    if found >= limit.n:
        wait = 1 if oldest is None else max(1, math.ceil((oldest + limit.window - now).total_seconds()))
        logs.warning(log, "limit.refused", kind=limit.kind, scope=limit.scope, who=logs.tag(who.hex()), count=found,
                     limit=limit.n, window_s=int(limit.window.total_seconds()), retry_after_s=wait)
        raise RateLimited(limit.kind, wait)
    tries.add(conn, limit.kind, who, now)


def take_daily(conn: Connection, limit: Daily, who: bytes, now: datetime) -> None:
    """Counts one try of `limit.kind` by `who` on `now`'s UTC day in the caller's transaction. Past `limit.n` it raises
    RateLimited, and the caller's transaction must roll back, which takes the try back."""
    day = now.astimezone(timezone.utc).date()
    n = tries.bump(conn, limit.kind, who, day)
    if n == 1:
        tries.trim_days(conn, limit.kind, day - timedelta(days=1))
    if n > limit.n:
        midnight = datetime.combine(day + timedelta(days=1), time(), timezone.utc)
        wait = max(1, math.ceil((midnight - now).total_seconds()))
        logs.warning(log, "limit.refused", kind=limit.kind, scope="client", who=logs.tag(who.hex()), count=n - 1,
                     limit=limit.n, window_s=24 * 3600, retry_after_s=wait)
        raise RateLimited(limit.kind, wait)
