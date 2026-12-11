"""Achievements (docs/systems/app.md): what an account has earned, across all its saves and playthroughs
(docs/decisions/account.md, "Achievements belong to the account, not the save"). The engine says which a save has earned
(`engine.earned`); the API records them here after each command, and an account keeps each for good: deleting a save
leaves them, a join gives the joined account the joining one's, and an account holding any is never pruned
(`db/accounts.py`). PgAchievements is on Postgres; NullAchievements answers when the app has no database. Callers hold
`Achievements`, never an implementation."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from psycopg.errors import ForeignKeyViolation
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError

from .. import logs
from ..clock import Clock
from ..db import achievements as rows
from ..db import failover, unit
from .interface import AccountsUnavailable

log = logging.getLogger("gotobeds.achievements")


@dataclass(frozen=True)
class Held:
    earned_at: datetime
    seen: bool
    """The jar shelf has been opened on it since it was lit (`see`); a newly lit jar is unseen until then."""


class Achievements(Protocol):
    def record(self, account_id: int, ids: Sequence[str]) -> list[str]:
        """Keeps each of `ids` on the account, earned now unless it already held it; the ids new to it, in `ids` order.
        An account a join has deleted keeps nothing: logged, and none are new. AccountsUnavailable."""
        ...

    def earned(self, account_id: int) -> dict[str, Held]:
        """Every achievement the account holds, with when it was earned and whether it has been seen. AccountsUnavailable."""
        ...

    def see(self, account_id: int, ids: Sequence[str]) -> None:
        """Marks each of `ids` the account holds as seen; an id it does not hold is ignored. AccountsUnavailable."""
        ...


class NullAchievements:
    """No database: nothing can be read or kept."""

    def record(self, account_id: int, ids: Sequence[str]) -> list[str]:
        raise AccountsUnavailable()

    def earned(self, account_id: int) -> dict[str, Held]:
        raise AccountsUnavailable()

    def see(self, account_id: int, ids: Sequence[str]) -> None:
        raise AccountsUnavailable()


def _unavailable() -> AccountsUnavailable:
    return AccountsUnavailable()


class PgAchievements:
    def __init__(self, engine: Engine, clock: Clock) -> None:
        self._engine = engine
        self._clock = clock

    def record(self, account_id: int, ids: Sequence[str]) -> list[str]:
        if not ids:
            return []
        try:
            with failover.translating(_unavailable), unit.write_one(self._engine) as conn:
                added = set(rows.record(conn, account_id, ids, self._clock()))
        except IntegrityError as ex:
            if not isinstance(ex.orig, ForeignKeyViolation):
                raise
            logs.warning(log, "achievements.not_kept", account=account_id, reason="account_gone")
            return []
        if added:
            logs.info(log, "achievements.earned", account=account_id, added=len(added))
        return [i for i in ids if i in added]

    def earned(self, account_id: int) -> dict[str, Held]:
        with failover.translating(_unavailable), unit.read(self._engine) as conn:
            return {i: Held(at, seen) for i, (at, seen) in rows.of_account(conn, account_id).items()}

    def see(self, account_id: int, ids: Sequence[str]) -> None:
        if not ids:
            return
        with failover.translating(_unavailable), unit.begin(self._engine) as conn:
            rows.mark_seen(conn, account_id, ids)
