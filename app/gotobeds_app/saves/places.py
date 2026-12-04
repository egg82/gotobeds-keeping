"""Save places (docs/systems.md, "Saves"): where a save's player is reading at the counter, kept so that leaving to the
menu and coming back draws exactly what was drawn. A place is not game state: it is never a command, never replayed,
never read by the rules, and neither the log's cap nor the daily command limit counts it. Each save has at most one,
written at a log length (`position`) and for a showing (the day, slot and beat on the counter then); the API holds it
to apply only while both still match, and falls back to the start of the current beat otherwise. Writes are last write
wins. PgPlaces is on Postgres; NullPlaces answers when the app has no database. Callers hold `Places`."""

import logging
from dataclasses import dataclass
from typing import Protocol

import psycopg
from sqlalchemy import Engine
from sqlalchemy.exc import DBAPIError

from .. import logs
from ..db import failover, unit
from ..db import places as rows
from .interface import Json, Unavailable

log = logging.getLogger("gotobeds.saves")


@dataclass(frozen=True)
class Place:
    position: int
    """The log length the place was written at."""
    showing: str
    """The showing it was written for, in the API's own key (api/place_views.py)."""
    fields: Json
    """What the API keeps in it, opaque here."""


class Places(Protocol):
    def get(self, account_id: int, save_id: int) -> Place | None:
        """The save's place, or None when it has none or the account has no such save. Unavailable("database")."""
        ...

    def put(self, account_id: int, save_id: int, place: Place) -> None:
        """Writes the save's place whole, replacing any. Best effort: a database error is logged, never raised, since the
        command it follows has already been written and a missing place only opens the beat at its start."""
        ...

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        """Sets `fields` on the save's place when it was written at `position`; whether it was. Unavailable("database")."""
        ...


def _unavailable() -> Unavailable:
    return Unavailable("database")


class PgPlaces:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self, account_id: int, save_id: int) -> Place | None:
        with failover.translating(_unavailable), unit.read(self._engine) as conn:
            found = rows.read(conn, account_id, save_id)
        return None if found is None else Place(found.position, found.showing, found.place)

    def put(self, account_id: int, save_id: int, place: Place) -> None:
        try:
            with failover.untracked(), unit.begin(self._engine) as conn:
                rows.put(conn, account_id, save_id, rows.PlaceRecord(place.position, place.showing, place.fields))
        except (DBAPIError, psycopg.Error) as ex:
            failure = failover.classify(ex)
            logs.warning(log, "save.place_not_kept", save=save_id, position=place.position,
                         kind="other" if failure is None else failure.kind)

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            return rows.mark(conn, account_id, save_id, position, fields)


class NullPlaces:
    """No database: no save has a place, and nothing is kept."""

    def get(self, account_id: int, save_id: int) -> Place | None:
        return None

    def put(self, account_id: int, save_id: int, place: Place) -> None:
        pass

    def mark(self, account_id: int, save_id: int, position: int, fields: Json) -> bool:
        return False
