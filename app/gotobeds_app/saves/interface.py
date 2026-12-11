"""Saves (docs/systems/app.md): several per account, each a seed plus the log of the player's commands, written forward
only (docs/decisions/days.md, "The game is deterministic; chance decides flavour only"). The implementation is
service.py, on Postgres; NullSaves answers when the app has no database. Callers hold this interface, never the
implementation.

A save is written by one request at a time: `append` names how many commands the caller last saw (`after`), and a log
that has moved on since is refused as Stale rather than merged. While a deploy rolls, two builds serve at once; each
write records the writing build's release, and a build older than a save's last writer neither reads nor writes it
(Unavailable "newer_build"), so an old build can never act on a log made under newer rules.

Commands are opaque here (a kind and a JSON payload); the engine defines and validates them."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import Connection

type Json = dict[str, object]
type Count = Callable[[Connection, datetime], None]
"""A count an append runs in its own transaction, given the clock's time, after the log's checks and before it writes:
raising refuses the append and rolls the count back with it. Another system's limit (accounts.Accounts.command_count),
handed in by the caller so this module need not know whose."""

MAX_SAVES = 5
"""Live saves per account."""
MAX_COMMANDS = 15000
"""The longest a save's log may grow: above the most commands a year's open hours allow, taken one hour at a time, and
far below where a whole-log replay runs the pod out of memory (the arithmetic: docs/engineering/saves.md, "Replay
cost"). Past it a command is refused and the log is kept whole: it bounds the replay a request can be made to do."""


@dataclass(frozen=True)
class Command:
    kind: str
    payload: Json
    beat: str | None = None
    """The kind of beat the command advanced (the engine's `beat_kind`), named on its `save.command` line and not stored."""


@dataclass(frozen=True)
class Info:
    """A save as its list shows it."""

    save_id: int
    """Unique across accounts; stable for the save's life, including across a join."""
    number: int
    """Within the account, from 1: given when the save is made and never given again, so a deleted save's number is
    not reused. Stable while the save stays in its account. A join gives the saves that move the next numbers of the
    account they join, in their old number order, after that account's own."""
    created_at: datetime
    updated_at: datetime
    """When its log last grew, or when it was made."""
    commands: int
    """The log's length: what a caller passes as `after` to append next."""


@dataclass(frozen=True)
class Snapshot:
    """The state the log's first `position` commands give, in the engine's stored form, which replay may start from to
    play only the commands after. Either the save's snapshot, a cache made under this build's rules by a read that
    replayed, or its checkpoint, which a command wrote under whatever rules that build had and which every later build
    reads: across a rules change the checkpoint is the truth and the log is history."""

    position: int
    state: Json
    format: int | None = None
    """For a checkpoint, the stored form it was written at (the engine's FORMAT then), which the reader carries forward;
    None for a snapshot, which is at the reader's own."""


@dataclass(frozen=True)
class Place:
    """Where the save's player is reading, kept beside the log and never part of it (saves/places.py)."""

    position: int
    """The log length the place was written at."""
    showing: str
    """The showing it was written for, in the API's own key (api/place/views.py)."""
    fields: Json
    """What the API keeps in it, opaque here."""


@dataclass(frozen=True)
class Stored:
    """A save, for the engine to replay."""

    info: Info
    seed: int
    """Non-negative, below 2**63; chosen by the store when the save is made, never by the caller."""
    tail: tuple[Command, ...]
    """The log's commands from the snapshot's position on (the whole log when there is no snapshot), in the order they
    were appended: replay starts from the snapshot and plays these, and `info.commands` is the position plus their
    count."""
    snapshot: Snapshot | None = None
    """Where replay starts: the snapshot made under this build's rules when it is at least as far as the checkpoint,
    else the checkpoint; at most the log's length; None when the save has neither or the load was `whole`."""
    place: Place | None = None
    """The save's place, read in the same statement; None when it has none."""


class SaveError(Exception):
    pass


class NotFound(SaveError):
    """No live save with that id belongs to that account (another account's save is NotFound too)."""


class LogFull(SaveError):
    """The log already holds MAX_COMMANDS commands, or would pass it; nothing was written."""


class Stale(SaveError):
    """The log has moved on since the caller's `after`; nothing was written."""

    def __init__(self, commands: int) -> None:
        super().__init__(f"the log has {commands} commands")
        self.commands = commands


class TooManySaves(SaveError):
    """The account already has MAX_SAVES live saves; nothing was made."""


class Unavailable(SaveError):
    """The save cannot be served by this process: `reason` is "newer_build" (a later release last wrote it),
    "database" (no database, or it failed) or "busy" (as many long loads as the process allows are running)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Saves(Protocol):
    def create(self, account_id: int) -> Info:
        """A new empty save for the account. TooManySaves at the cap."""
        ...

    def list(self, account_id: int) -> list[Info]:
        """The account's live saves, oldest first (by `number`)."""
        ...

    def load(self, account_id: int, save_id: int, whole: bool = False, cached: bool = True) -> Stored:
        """The save from its snapshot or checkpoint on, or with its whole log and neither when `whole`; never from the
        snapshot when not `cached`, so the start is what any build of these rules would read. NotFound;
        Unavailable("newer_build")."""
        ...

    def append(self, account_id: int, save_id: int, after: int, commands: Sequence[Command], snapshot: Json | None = None,
               count: Count | None = None, place: Place | None = None) -> Info:
        """Appends `commands` (at least one) atomically, all or none, if the log still has exactly `after` commands and
        stays within MAX_COMMANDS and `count`, when given, does not raise (whatever it raises leaves, and nothing is
        written). NotFound; Stale; LogFull; Unavailable("newer_build"). The save then records this
        build's release. `snapshot`, the state the grown log gives in the engine's stored form, is written with them as
        the save's checkpoint, at the store's format and only forward (never over one at a later position or a newer
        format), and `place`, when given, as its place, in the same statement: the commands,
        the checkpoint and the place commit together or not at all. Each command is stamped with the clock's time and logged as `save.command` (its position,
        kind, beat when the command names one, and the seconds since the save's previous command, left out when that
        one's time is unknown), never with its payload."""
        ...

    def keep(self, account_id: int, save_id: int, snapshot: Snapshot) -> None:
        """Writes `snapshot`, the state the save's first `position` commands give, as its snapshot under this build's
        rules, for a read that replayed past the snapshot or checkpoint it loaded; never as its checkpoint. Best effort: it never raises, never waits on a lock
        and never holds the save's row, so a read answers whether or not it was written. Nothing is written when the save
        holds a snapshot at a later position, or one at that position under these rules, or a later build last wrote it.
        During a deploy two builds share the save's one snapshot, and each read that replayed takes it at the same
        position for its own build; once the older build is gone the save's next read takes it for good."""
        ...

    def delete(self, account_id: int, save_id: int) -> None:
        """Removes the save for good, the account's last one too: an account with no save stays
        (docs/decisions/account.md, "The account is the browser"). NotFound."""
        ...


class NullSaves:
    """No database: nothing can be read or written."""

    def create(self, account_id: int) -> Info:
        raise Unavailable("database")

    def list(self, account_id: int) -> list[Info]:
        raise Unavailable("database")

    def load(self, account_id: int, save_id: int, whole: bool = False, cached: bool = True) -> Stored:
        raise Unavailable("database")

    def append(self, account_id: int, save_id: int, after: int, commands: Sequence[Command], snapshot: Json | None = None,
               count: Count | None = None, place: Place | None = None) -> Info:
        raise Unavailable("database")

    def keep(self, account_id: int, save_id: int, snapshot: Snapshot) -> None:
        pass

    def delete(self, account_id: int, save_id: int) -> None:
        raise Unavailable("database")
