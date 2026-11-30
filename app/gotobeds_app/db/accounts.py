"""Accounts and their sessions: the rows. The policy (token making, what a join may do) is accounts/; this module only
reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from datetime import datetime

from sqlalchemy import Connection, delete, insert, select, update

from .tables import accounts, saves, sessions


def create_account(conn: Connection, now: datetime) -> int:
    return int(conn.execute(insert(accounts).values(created_at=now).returning(accounts.c.id)).scalar_one())


def insert_session(conn: Connection, account_id: int, token_hash: bytes, now: datetime) -> int:
    return int(conn.execute(insert(sessions).values(account_id=account_id, token_hash=token_hash, created_at=now)
                            .returning(sessions.c.id)).scalar_one())


def account_of_session(conn: Connection, token_hash: bytes) -> int | None:
    found = conn.execute(select(sessions.c.account_id).where(sessions.c.token_hash == token_hash)).scalar_one_or_none()
    return None if found is None else int(found)


def lock_accounts(conn: Connection, ids: set[int]) -> set[int]:
    """Holds these account rows, lowest id first (two requests crossing each other never deadlock); the ids that exist."""
    found = conn.execute(select(accounts.c.id).where(accounts.c.id.in_(sorted(ids))).order_by(accounts.c.id)
                         .with_for_update()).scalars()
    return {int(i) for i in found}


def move_sessions(conn: Connection, from_id: int, to_id: int) -> None:
    conn.execute(update(sessions).where(sessions.c.account_id == from_id).values(account_id=to_id))


def move_saves(conn: Connection, from_id: int, to_id: int) -> int:
    """Every save of one account becomes the other's, ids unchanged; how many moved."""
    return conn.execute(update(saves).where(saves.c.account_id == from_id).values(account_id=to_id)).rowcount


def delete_account(conn: Connection, account_id: int) -> None:
    """Its sessions and codes go with it."""
    conn.execute(delete(accounts).where(accounts.c.id == account_id))
