"""An account's achievements: the rows. Which are earned is the engine's (`engine/standing/achievements.py`); this
module only reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .tables import achievements


def record(conn: Connection, account_id: int, ids: Sequence[str], now: datetime) -> list[str]:
    """Adds each of `ids` the account does not hold yet, earned `now`; the ids added. One already held keeps its time."""
    if not ids:
        return []
    added = conn.execute(pg_insert(achievements)
                         .values([{"account_id": account_id, "achievement": i, "earned_at": now} for i in ids])
                         .on_conflict_do_nothing().returning(achievements.c.achievement)).scalars()
    return [str(i) for i in added]


def of_account(conn: Connection, account_id: int) -> dict[str, datetime]:
    """Every achievement the account holds, with when it was earned."""
    rows = conn.execute(select(achievements.c.achievement, achievements.c.earned_at)
                        .where(achievements.c.account_id == account_id))
    return {str(a): at for a, at in rows}


def copy(conn: Connection, from_id: int, to_id: int) -> None:
    """Gives `to_id` every achievement `from_id` holds that it does not, keeping when each was earned (a join, before
    `from_id` is deleted)."""
    held = select(achievements.c.achievement, achievements.c.earned_at).where(achievements.c.account_id == from_id)
    rows = [{"account_id": to_id, "achievement": a, "earned_at": at} for a, at in conn.execute(held)]
    if rows:
        conn.execute(pg_insert(achievements).values(rows).on_conflict_do_nothing())

