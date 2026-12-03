"""Accounts and their sessions: the rows. The policy (token making, what a join may do) is accounts/; this module only
reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from datetime import datetime

from sqlalchemy import ColumnElement, Connection, and_, delete, exists, insert, select, update

from .tables import accounts, achievements, saves, sessions, transfer_codes


def create_account(conn: Connection, now: datetime) -> int:
    return int(conn.execute(insert(accounts).values(created_at=now).returning(accounts.c.id)).scalar_one())


def take_number(conn: Connection, account_id: int) -> int:
    """The next save number of the account, which never comes again; hold the account's row (`lock_accounts`) first."""
    return int(conn.execute(update(accounts).where(accounts.c.id == account_id)
                            .values(next_save_number=accounts.c.next_save_number + 1)
                            .returning(accounts.c.next_save_number - 1)).scalar_one())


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
    """Every save of one account becomes the other's, ids unchanged and numbers cleared (db/saves.py `renumber` gives
    them the new account's); how many moved."""
    return conn.execute(update(saves).where(saves.c.account_id == from_id)
                        .values(account_id=to_id, number=None)).rowcount


def delete_account(conn: Connection, account_id: int) -> None:
    """Its sessions and codes go with it."""
    conn.execute(delete(accounts).where(accounts.c.id == account_id))


def _unused(quiet_since: datetime, now: datetime) -> ColumnElement[bool]:
    return and_(accounts.c.created_at < quiet_since,
                ~exists().where(saves.c.account_id == accounts.c.id),
                ~exists().where(achievements.c.account_id == accounts.c.id),
                ~exists().where(sessions.c.account_id == accounts.c.id, sessions.c.created_at >= quiet_since),
                ~exists().where(transfer_codes.c.account_id == accounts.c.id, transfer_codes.c.expires_at > now))


def prune_unused(conn: Connection, quiet_since: datetime, now: datetime, batch: int) -> int:
    """Deletes up to `batch` accounts, lowest id first, that are older than `quiet_since` and hold no save, no
    achievement, no session made since then and no transfer code live at `now`; how many went. Never one that has a save: the
    candidates are locked first (skipping any a request is using, which waits on our lock if it comes later), then
    deleted by a second statement that tests again under those locks, so a save or session written in between is
    seen or blocked, never cascaded away."""
    candidates = select(accounts.c.id).where(_unused(quiet_since, now)).order_by(accounts.c.id).limit(batch)
    ids = [int(i) for i in conn.execute(candidates.with_for_update(skip_locked=True)).scalars()]
    if not ids:
        return 0
    return conn.execute(delete(accounts).where(accounts.c.id.in_(ids), _unused(quiet_since, now))).rowcount
