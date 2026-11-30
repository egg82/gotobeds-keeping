"""Rate-limit tries: one row per counted request, shared by every pod. `who` is whatever the caller keys a client by
(accounts/limits.py stores a keyed hash, never an address). The policy is the caller's; this module holds, counts,
trims and inserts in the caller's transaction. Wall times are the caller's clock, never the database's."""

from datetime import datetime

from sqlalchemy import Connection, delete, func, insert, select

from .tables import tries

_LOCK_SPACE = 0x74727931   # 'try1': the advisory lock space the tries are serialised in


def hold(conn: Connection, kind: str, who: bytes) -> None:
    """Until the transaction ends, no other transaction counts or adds tries of `kind` by `who`, so a count and the add
    that follows it are one step across pods. Other clients do not wait on each other."""
    key = func.hashtext(func.concat(kind, ":", func.encode(who, "hex")))
    conn.execute(select(func.pg_advisory_xact_lock(_LOCK_SPACE, key)))


def trim(conn: Connection, kind: str, before: datetime) -> int:
    """Deletes the tries of `kind` at or before `before` that no other transaction holds; how many went. One held is left
    for the next trim, so a trim never waits (a count reads only tries inside its window)."""
    expired = select(tries.c.id).where(tries.c.kind == kind, tries.c.at <= before).with_for_update(skip_locked=True)
    return conn.execute(delete(tries).where(tries.c.id.in_(expired))).rowcount


def count(conn: Connection, kind: str, who: bytes, since: datetime) -> tuple[int, datetime | None]:
    """The tries of `kind` by `who` after `since`: how many, and the earliest (None with none)."""
    row = conn.execute(select(func.count(), func.min(tries.c.at))
                       .where(tries.c.kind == kind, tries.c.who == who, tries.c.at > since)).one()
    return int(row[0]), row[1]


def add(conn: Connection, kind: str, who: bytes, at: datetime) -> None:
    conn.execute(insert(tries).values(kind=kind, who=who, at=at))
