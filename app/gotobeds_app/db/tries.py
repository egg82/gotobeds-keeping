"""Rate-limit tries, shared by every pod: one row per counted request (`tries`), or for a daily limit one row per kind,
client and day holding that day's count (`daily_tries`). `who` is whatever the caller keys a client by
(accounts/limits.py stores a keyed hash, never an address). The policy is the caller's; this module holds, counts,
trims and inserts in the caller's transaction. Wall times and days are the caller's clock, never the database's."""

from datetime import date, datetime

from sqlalchemy import Connection, delete, func, insert, select
from sqlalchemy.dialects.postgresql import insert as upsert

from .tables import daily_tries, tries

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


def bump(conn: Connection, kind: str, who: bytes, day: date) -> int:
    """Adds one to `who`'s count of `kind` on `day` and returns it, in one statement. The row stays locked until the
    transaction ends, so a client's concurrent counts take turns; a rollback takes the try back."""
    new = upsert(daily_tries).values(kind=kind, who=who, day=day, n=1)
    counted = new.on_conflict_do_update(index_elements=["kind", "who", "day"], set_={"n": daily_tries.c.n + 1})
    return int(conn.execute(counted.returning(daily_tries.c.n)).scalar_one())


def trim_days(conn: Connection, kind: str, before: date) -> int:
    """Deletes every client's counts of `kind` on days before `before`; how many went."""
    return conn.execute(delete(daily_tries).where(daily_tries.c.kind == kind, daily_tries.c.day < before)).rowcount
