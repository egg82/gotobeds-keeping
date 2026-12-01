"""Saves and their command logs: the rows, as typed records. The policy (the cap, what a newer build may do) is saves/;
this module only reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, Row, delete, func, insert, select, update

from . import accounts as account_rows
from .tables import save_commands, saves

Json = dict[str, object]


@dataclass(frozen=True)
class SaveRecord:
    id: int
    seed: int
    created_at: datetime
    updated_at: datetime
    commands: int
    release: int
    number: int | None
    """None only for a save a build older than the numbers wrote; `number_unnumbered` gives it one."""


@dataclass(frozen=True)
class CommandRecord:
    kind: str
    payload: Json


def _record(row: Row[Any]) -> SaveRecord:
    return SaveRecord(id=row.id, seed=row.seed, created_at=row.created_at, updated_at=row.updated_at,
                      commands=row.commands, release=row.release, number=row.number)


def live_count(conn: Connection, account_id: int) -> int:
    return int(conn.execute(select(func.count()).select_from(saves).where(saves.c.account_id == account_id)).scalar_one())


def insert_save(conn: Connection, account_id: int, seed: int, now: datetime, release: int) -> SaveRecord:
    row = conn.execute(insert(saves).values(account_id=account_id, seed=seed, created_at=now, updated_at=now,
                                            commands=0, release=release,
                                            number=account_rows.take_number(conn, account_id)).returning(*saves.c)).one()
    return _record(row)


def number_unnumbered(conn: Connection, account_id: int) -> None:
    """Numbers, oldest first, the account's saves that have none; hold the account's row first."""
    ids = conn.execute(select(saves.c.id).where(saves.c.account_id == account_id, saves.c.number.is_(None))
                       .order_by(saves.c.created_at, saves.c.id)).scalars().all()
    renumber(conn, [int(i) for i in ids], account_id)


def ids_of_account(conn: Connection, account_id: int) -> list[int]:
    """The account's save ids in number order, unnumbered ones last."""
    found = conn.execute(select(saves.c.id).where(saves.c.account_id == account_id)
                         .order_by(saves.c.number.nulls_last(), saves.c.created_at, saves.c.id))
    return [int(i) for i in found.scalars()]


def renumber(conn: Connection, save_ids: list[int], account_id: int) -> None:
    """Gives each save, in order, the next number of the account it now belongs to; hold that account's row first."""
    for save_id in save_ids:
        conn.execute(update(saves).where(saves.c.id == save_id).values(number=account_rows.take_number(conn, account_id)))


def of_account(conn: Connection, account_id: int) -> list[SaveRecord]:
    """The account's saves in number order, unnumbered ones last."""
    found = conn.execute(select(*saves.c).where(saves.c.account_id == account_id)
                         .order_by(saves.c.number.nulls_last(), saves.c.created_at, saves.c.id))
    return [_record(r) for r in found]


def with_commands(conn: Connection, account_id: int, save_id: int) -> tuple[SaveRecord, list[CommandRecord]] | None:
    """One save and its whole log, from a single statement so they agree; None when the account has no such save."""
    rows = conn.execute(
        select(*saves.c, save_commands.c.kind, save_commands.c.payload)
        .select_from(saves.outerjoin(save_commands, save_commands.c.save_id == saves.c.id))
        .where(saves.c.id == save_id, saves.c.account_id == account_id).order_by(save_commands.c.position)).all()
    if not rows:
        return None
    return _record(rows[0]), [CommandRecord(r.kind, dict(r.payload)) for r in rows if r.kind is not None]


def lock(conn: Connection, account_id: int, save_id: int) -> SaveRecord | None:
    """The save's row, held until the transaction ends; None when the account has no such save."""
    row = conn.execute(select(*saves.c).where(saves.c.id == save_id, saves.c.account_id == account_id)
                       .with_for_update()).one_or_none()
    return None if row is None else _record(row)


def append(conn: Connection, held: SaveRecord, commands: list[CommandRecord], now: datetime, release: int) -> SaveRecord:
    """Adds `commands` to the log of a save `lock` returned, and records the count, the time and the writing build."""
    conn.execute(insert(save_commands), [{"save_id": held.id, "position": held.commands + i, "kind": c.kind,
                                          "payload": c.payload} for i, c in enumerate(commands)])
    row = conn.execute(update(saves).where(saves.c.id == held.id)
                       .values(commands=held.commands + len(commands), updated_at=now, release=release)
                       .returning(*saves.c)).one()
    return _record(row)


def delete_save(conn: Connection, account_id: int, save_id: int) -> bool:
    """Removes the save and its log; False when the account has no such save."""
    return conn.execute(delete(saves).where(saves.c.id == save_id, saves.c.account_id == account_id)).rowcount == 1
