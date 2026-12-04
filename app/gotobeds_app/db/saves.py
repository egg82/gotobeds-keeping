"""Saves and their command logs: the rows, as typed records. The policy (the cap, what a newer build may do) is saves/;
this module only reads and writes, in the caller's transaction. Wall times are the caller's clock, never the database's."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, Row, and_, case, delete, false, func, insert, literal, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import insert as upsert

from . import accounts as account_rows
from .checkpoints import CheckpointRecord, written
from .places import PlaceRecord
from .tables import save_checkpoints, save_commands, save_places, save_snapshots, saves

Json = dict[str, object]


@dataclass(frozen=True)
class SaveRecord:
    id: int
    seed: int
    created_at: datetime
    updated_at: datetime
    commands: int
    release: int
    number: int


@dataclass(frozen=True)
class CommandRecord:
    kind: str
    payload: Json


@dataclass(frozen=True)
class TimedCommand:
    position: int
    kind: str
    payload: Json
    committed_at: datetime | None
    """None for a row written before the column: its time is unknown, never guessed."""


@dataclass(frozen=True)
class SnapshotRecord:
    position: int
    state: Json
    format: int | None = None
    """The checkpoint's stored format; None for a snapshot, made under the reader's own rules and so at its format."""


type Loaded = tuple[SaveRecord, list[CommandRecord], SnapshotRecord | None, PlaceRecord | None]
"""A save, the commands from its start's position on, that start (its snapshot or its checkpoint), and its place."""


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


def ids_of_account(conn: Connection, account_id: int) -> list[int]:
    """The account's save ids in number order."""
    found = conn.execute(select(saves.c.id).where(saves.c.account_id == account_id).order_by(saves.c.number))
    return [int(i) for i in found.scalars()]


def number_into(conn: Connection, save_ids: list[int], account_id: int) -> None:
    """Each save, in order, becomes the account's with the account's next number; hold that account's row first."""
    for save_id in save_ids:
        conn.execute(update(saves).where(saves.c.id == save_id)
                     .values(account_id=account_id, number=account_rows.take_number(conn, account_id)))


def of_account(conn: Connection, account_id: int) -> list[SaveRecord]:
    """The account's saves in number order."""
    found = conn.execute(select(*saves.c).where(saves.c.account_id == account_id).order_by(saves.c.number))
    return [_record(r) for r in found]


@dataclass(frozen=True)
class Listed:
    account_id: int
    save_id: int
    commands: int
    release: int


def every(conn: Connection) -> list[Listed]:
    """Every save of every account, in id order."""
    found = conn.execute(select(saves.c.account_id, saves.c.id, saves.c.commands, saves.c.release).order_by(saves.c.id))
    return [Listed(r.account_id, r.id, r.commands, r.release) for r in found]


def with_commands(conn: Connection, account_id: int, save_id: int, rules: str | None,
                  limit: int | None = None, cached: bool = True) -> Loaded | None:
    """One save, where a load starts and the commands from there (the whole log when it has no start, or `rules` is None),
    the first `limit` of them when given, from a single statement so they agree; None when the account has no such save.
    The start is its snapshot made under `rules` when that is at least as far as its checkpoint, else its checkpoint,
    whatever rules made it; never the snapshot when not `cached`. The start's state is sent on the first row only."""
    snap, point = save_snapshots.c, save_checkpoints.c
    snapped = false() if rules is None or not cached else and_(snap.save_id == saves.c.id, snap.rules == rules)
    pointed = false() if rules is None else point.save_id == saves.c.id
    from_snap = and_(snap.position.is_not(None), or_(point.position.is_(None), snap.position >= point.position))
    position = case((from_snap, snap.position), else_=point.position)
    first = or_(save_commands.c.position.is_(None), save_commands.c.position == func.coalesce(position, 0))
    rows = conn.execute(
        select(*saves.c, save_commands.c.kind, save_commands.c.payload, position.label("snap_position"),
               case((and_(first, from_snap), snap.state), (first, point.state)).label("snap_state"),
               case((~from_snap, point.format)).label("snap_format"), save_places.c.position.label("place_position"),
               save_places.c.showing.label("place_showing"), case((first, save_places.c.place)).label("place_fields"))
        .select_from(saves.outerjoin(save_snapshots, snapped).outerjoin(save_checkpoints, pointed)
                     .outerjoin(save_places, save_places.c.save_id == saves.c.id)
                     .outerjoin(save_commands, and_(save_commands.c.save_id == saves.c.id,
                                                    save_commands.c.position >= func.coalesce(position, 0))))
        .where(saves.c.id == save_id, saves.c.account_id == account_id).order_by(save_commands.c.position).limit(limit)).all()
    if not rows:
        return None
    head = rows[0]
    snapshot = None if head.snap_position is None else SnapshotRecord(head.snap_position, dict(head.snap_state), head.snap_format)
    place = None if head.place_position is None else PlaceRecord(head.place_position, head.place_showing, dict(head.place_fields))
    return _record(head), [CommandRecord(r.kind, dict(r.payload)) for r in rows if r.kind is not None], snapshot, place


@dataclass(frozen=True)
class Locked:
    record: SaveRecord
    last_at: datetime | None
    """When its last command was committed: None when it has none or it predates the column. Read in the locking
    statement, from the snapshot taken before any wait for the row: if another request moved the log meanwhile, the
    count the caller checks has moved too, and it refuses before using this."""


def lock(conn: Connection, account_id: int, save_id: int) -> Locked | None:
    """The save's row, held until the transaction ends; None when the account has no such save."""
    last = select(save_commands.c.committed_at).where(save_commands.c.save_id == saves.c.id,
                                                      save_commands.c.position == saves.c.commands - 1)
    row = conn.execute(select(*saves.c, last.scalar_subquery().label("last_at"))
                       .where(saves.c.id == save_id, saves.c.account_id == account_id)
                       .with_for_update(of=saves)).one_or_none()
    return None if row is None else Locked(_record(row), row.last_at)


def append(conn: Connection, held: SaveRecord, commands: list[CommandRecord], now: datetime, release: int,
           checkpoint: CheckpointRecord | None = None, place: PlaceRecord | None = None) -> SaveRecord:
    """Adds `commands` to the log of a save `lock` returned, and records the count, the time and the writing build.
    `checkpoint` is the state the grown log gives: it becomes the save's checkpoint at the log's new length, forward only
    (`checkpoints.written`), in the same statement as the count. `place` replaces the save's place in that statement
    too, so the count, the checkpoint and the place commit together or not at all."""
    total = held.commands + len(commands)
    conn.execute(insert(save_commands), [{"save_id": held.id, "position": held.commands + i, "kind": c.kind,
                                          "payload": c.payload, "committed_at": now} for i, c in enumerate(commands)])
    counted = update(saves).where(saves.c.id == held.id).values(commands=total, updated_at=now, release=release)
    if checkpoint is not None:
        counted = counted.add_cte(written(held.id, total, release, checkpoint).cte("checkpoint"))
    if place is not None:
        kept = upsert(save_places).values(save_id=held.id, position=place.position, showing=place.showing, place=place.place)
        kept = kept.on_conflict_do_update(index_elements=[save_places.c.save_id], set_={
            "position": kept.excluded.position, "showing": kept.excluded.showing, "place": kept.excluded.place})
        counted = counted.add_cte(kept.cte("place"))
    return _record(conn.execute(counted.returning(*saves.c)).one())


def keep_snapshot(conn: Connection, account_id: int, save_id: int, release: int, rules: str, snapshot: SnapshotRecord) -> bool:
    """Writes `snapshot`, made under `rules`, as the save's snapshot without holding the save's row; whether it was
    written. Nothing is written when the account has no such save, a later release than `release` last wrote it, its log
    is shorter than the snapshot's position, or its snapshot is at a later position, or at the same one under the same
    rules. The caller bounds lock waits: a command being written holds the snapshot row, and a first snapshot's foreign
    key check waits on the save's row while a command holds it."""
    source = select(saves.c.id, literal(snapshot.position), literal(rules), literal(snapshot.state, JSONB)).where(
        saves.c.id == save_id, saves.c.account_id == account_id, saves.c.release <= release,
        saves.c.commands >= snapshot.position)
    new = upsert(save_snapshots).from_select(["save_id", "position", "rules", "state"], source)
    new = new.on_conflict_do_update(
        index_elements=[save_snapshots.c.save_id],
        set_={"position": new.excluded.position, "rules": new.excluded.rules, "state": new.excluded.state},
        where=or_(save_snapshots.c.position < new.excluded.position,
                  and_(save_snapshots.c.position == new.excluded.position, save_snapshots.c.rules != new.excluded.rules)))
    return conn.execute(new).rowcount == 1


def timed_log(conn: Connection, save_id: int) -> tuple[SaveRecord, list[TimedCommand]] | None:
    """One save of any account and its whole log with each command's commit time, for measuring play; None when there is
    no such save."""
    head = conn.execute(select(*saves.c).where(saves.c.id == save_id)).one_or_none()
    if head is None:
        return None
    found = conn.execute(select(save_commands).where(save_commands.c.save_id == save_id).order_by(save_commands.c.position))
    return _record(head), [TimedCommand(r.position, r.kind, dict(r.payload), r.committed_at) for r in found]


def timed_ids(conn: Connection) -> list[int]:
    """Every save with at least one command whose commit time is known, in id order."""
    found = conn.execute(select(save_commands.c.save_id).where(save_commands.c.committed_at.is_not(None))
                         .group_by(save_commands.c.save_id).order_by(save_commands.c.save_id))
    return [int(i) for i in found.scalars()]


def delete_save(conn: Connection, account_id: int, save_id: int) -> bool:
    """Removes the save and its log; False when the account has no such save."""
    return conn.execute(delete(saves).where(saves.c.id == save_id, saves.c.account_id == account_id)).rowcount == 1
