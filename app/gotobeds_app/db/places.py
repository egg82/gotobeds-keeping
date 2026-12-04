"""Save places: where each save's player is reading, one row per save beside its log. Rows only; what a place holds and
when it still applies is saves/places.py. Every statement names the account, so one account never reads or writes
another's place."""

from dataclasses import dataclass

from sqlalchemy import Connection, ScalarSelect, func, literal, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import insert as upsert

from .tables import save_places, saves

Json = dict[str, object]


@dataclass(frozen=True)
class PlaceRecord:
    position: int
    """The log length the place was written at."""
    showing: str
    place: Json


def _owned(account_id: int, save_id: int) -> ScalarSelect[int]:
    return select(saves.c.id).where(saves.c.id == save_id, saves.c.account_id == account_id).scalar_subquery()


def read(conn: Connection, account_id: int, save_id: int) -> PlaceRecord | None:
    row = conn.execute(select(save_places).where(save_places.c.save_id == _owned(account_id, save_id))).one_or_none()
    return None if row is None else PlaceRecord(row.position, row.showing, dict(row.place))


def put(conn: Connection, account_id: int, save_id: int, record: PlaceRecord) -> bool:
    """Writes the save's place whole; False when the account has no such save."""
    source = select(saves.c.id, literal(record.position), literal(record.showing), literal(record.place, JSONB)).where(
        saves.c.id == save_id, saves.c.account_id == account_id)
    new = upsert(save_places).from_select(["save_id", "position", "showing", "place"], source)
    new = new.on_conflict_do_update(index_elements=[save_places.c.save_id], set_={
        "position": new.excluded.position, "showing": new.excluded.showing, "place": new.excluded.place})
    return conn.execute(new).rowcount == 1


def mark(conn: Connection, account_id: int, save_id: int, position: int, fields: Json) -> bool:
    """Sets `fields` on the save's place if it was written at `position`; whether it was."""
    done = conn.execute(update(save_places).where(save_places.c.save_id == _owned(account_id, save_id),
                                                  save_places.c.position == position)
                        .values(place=func.jsonb_concat(save_places.c.place, literal(fields, JSONB))))
    return done.rowcount == 1
