"""An account's achievements: the rows. Which are earned is the engine's (`engine/standing/achievements.py`); this
module only reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Connection, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .tables import achievements


def record(conn: Connection, account_id: int, ids: Sequence[str], now: datetime) -> list[str]:
    """Adds each of `ids` the account does not hold yet, earned `now` and not yet seen; the ids added. One already held
    keeps its time and whether it was seen."""
    if not ids:
        return []
    added = conn.execute(pg_insert(achievements)
                         .values([{"account_id": account_id, "achievement": i, "earned_at": now} for i in ids])
                         .on_conflict_do_nothing().returning(achievements.c.achievement)).scalars()
    return [str(i) for i in added]


def of_account(conn: Connection, account_id: int) -> dict[str, tuple[datetime, bool]]:
    """Every achievement the account holds: when it was earned, and whether it has been seen since."""
    rows = conn.execute(select(achievements.c.achievement, achievements.c.earned_at, achievements.c.seen)
                        .where(achievements.c.account_id == account_id))
    return {str(a): (at, bool(seen)) for a, at, seen in rows}


def mark_seen(conn: Connection, account_id: int, ids: Sequence[str]) -> None:
    conn.execute(update(achievements).where(achievements.c.account_id == account_id,
                                            achievements.c.achievement.in_(list(ids))).values(seen=True))


def copy(conn: Connection, from_id: int, to_id: int) -> None:
    """Gives `to_id` every achievement `from_id` holds that it does not, keeping when each was earned and whether it was
    seen (a join, before `from_id` is deleted)."""
    held = select(achievements.c.achievement, achievements.c.earned_at, achievements.c.seen) \
        .where(achievements.c.account_id == from_id)
    rows = [{"account_id": to_id, "achievement": a, "earned_at": at, "seen": seen} for a, at, seen in conn.execute(held)]
    if rows:
        conn.execute(pg_insert(achievements).values(rows).on_conflict_do_nothing())
