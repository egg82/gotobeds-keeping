"""Save places (docs/systems/app.md, "Saves"): where a save's player is reading at the counter, kept so that leaving to the
menu and coming back draws exactly what was drawn. A place is not game state: it is never a command, never replayed,
never read by the rules, and neither the log's cap nor the daily command limit counts it. Each save has at most one,
written at a log length (`position`) and for a showing (the day, slot and beat on the counter then); the API holds it
to apply only while both still match, and falls back to the start of the current beat otherwise. Writes are last write
wins. A command reads the place with the log it loads and writes the next with the commands it appends
(`Saves.load`, `Saves.append`), so it costs no round trip of its own. PgPlaces is on Postgres; NullPlaces answers when the app has no database. Callers hold `Places`."""

from typing import Protocol

from sqlalchemy import Engine

from ..db import failover, unit
from ..db import places as rows
from .interface import Json, Place, Unavailable


class Places(Protocol):
    def put(self, account_id: int, save_id: int, place: Place) -> None:
        """Writes the save's place whole, replacing any. A command writes its place with the log (`Saves.append`); this is
        for a reading moved on in a save that holds no place for its log length yet. Unavailable("database")."""
        ...

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        """Sets `fields` on the save's place when it was written at `position`; whether it was. Unavailable("database")."""
        ...


def _unavailable() -> Unavailable:
    return Unavailable("database")


class PgPlaces:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def put(self, account_id: int, save_id: int, place: Place) -> None:
        with failover.translating(_unavailable), unit.write_one(self._engine) as conn:
            rows.put(conn, account_id, save_id, rows.PlaceRecord(place.position, place.showing, place.fields))

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        with failover.translating(_unavailable), unit.write_one(self._engine) as conn:
            return rows.mark(conn, account_id, save_id, position, fields)


class NullPlaces:
    """No database: nothing is kept."""

    def put(self, account_id: int, save_id: int, place: Place) -> None:
        pass

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        return False
