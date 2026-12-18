"""A save as the API shows it: its stable number and its in-game date. Never a wall-clock "ago": a save's `updated_at`
orders the list and nothing more. `feast` and `village_names` mean the same as on `StateView`."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel

from .. import engine, logs
from ..saves.interface import Info, NotFound, Snapshot, Stored, Unavailable
from ..services import Services
from .day_views import MarkView, day_at

log = logging.getLogger("gotobeds.api")


class LogRefused(RuntimeError):
    """A stored log the current rules refuse on replay: a defect in a rules change, never the player's. The save is
    untouched; the API answers 503 `save_refused` for it, and the list shows it without a summary."""

    def __init__(self, save_id: int, position: int, reason: str):
        super().__init__(f"stored log refused on replay: {reason}")
        self.save_id, self.position, self.reason = save_id, position, reason


class SaveSummary(BaseModel):
    """Where the save's calendar stands, from replaying its log; the page never shows a year."""

    day: int
    """The day number of the save's calendar, counted from its first day."""
    weekday: str
    """Lower-case English name, "monday" to "sunday"."""
    day_of_month: int
    month: int
    feast: MarkView | None
    village_names: list[str]
    """Empty once an ending is fixed: no visit or event comes."""
    ended: str | None
    """The ending's own title, as its end card has it, once play is over; None before, so also between the ending being
    fixed and its card, where the date alone is said."""


class SaveInfo(BaseModel):
    save_id: int
    """Unique across accounts; names the save in every route."""
    number: int
    """The save's number within its account, at least 1: given when the save is made, never reused after a delete, and
    kept while the save stays. A join gives the saves that move new numbers after the code account's."""
    created_at: datetime
    updated_at: datetime
    """When its log last grew, or when it was made. For ordering; never shown as a time ago."""
    commands: int
    summary: SaveSummary | None
    """None when a newer build last wrote the save and this one cannot replay it, or when the current rules refuse its
    log (`save.replay_refused`, a defect); the page shows its number alone."""


@dataclass(frozen=True)
class Fallback:
    """Why a read passed over where it started for the whole log, by codes and positions only."""

    reason: str
    """"snapshot_unread" (its snapshot or checkpoint cannot be read under this build's form) or "tail_refused" (the
    rules refuse a command after it)."""
    position: int
    """The snapshot's position when unread; the refused command's when refused."""
    cause: str
    """The upgrade chain's cause (`Unreadable.cause`, e.g. "no step for FORMAT 1->2") or the rules' refusal code."""


type Whole = Callable[[Fallback], Stored]
"""Loads the save's whole log with no snapshot, told why a read falls back to it."""


def replayed(stored: Stored, world: engine.World, whole: Whole) -> tuple[Stored, engine.State]:
    """The state the stored log gives, and the save it was replayed from: from its snapshot, this build's own or a
    checkpoint carried through the upgrade chain, over the commands after it. A snapshot that cannot be read, or whose
    later commands the rules refuse, is passed over for the save `whole` loads, replayed from the seed: the last
    resort. A log the current rules refuse from the seed is a defect in a rules change, not the player's: it raises."""
    snapshot = stored.snapshot
    if snapshot is not None:
        try:
            start = engine.state_from_stored(engine.FORMAT if snapshot.format is None else snapshot.format, snapshot.state)
        except engine.Unreadable as unread:
            fallback = Fallback("snapshot_unread", snapshot.position, unread.cause)
        else:
            commands = _commands(stored)
            try:
                return stored, engine.replay(stored.seed, commands, world, start=start)
            except engine.Refused as refused:
                at = snapshot.position + refused_at(stored.seed, commands, world, start)
                fallback = Fallback("tail_refused", at, refused.reason)
        logs.warning(log, f"save.{fallback.reason}", save=stored.info.save_id, position=fallback.position,
                     format=snapshot.format, cause=fallback.cause)
        stored = whole(fallback)
    return stored, _from_seed(stored, world)


def _commands(stored: Stored) -> list[engine.Command]:
    return [engine.from_wire(c.kind, dict(c.payload)) for c in stored.tail]


def _from_seed(stored: Stored, world: engine.World) -> engine.State:
    commands = _commands(stored)
    try:
        return engine.replay(stored.seed, commands, world)
    except engine.Refused as refused:
        position = refused_at(stored.seed, commands, world)
        logs.error(log, "save.replay_refused", save=stored.info.save_id, position=position, reason=refused.reason)
        raise LogRefused(stored.info.save_id, position, refused.reason) from refused


def refused_at(seed: int, commands: list[engine.Command], world: engine.World, start: engine.State | None = None) -> int:
    """The index of the first command the rules refuse, stepping from `start` (or a new game); only after a replay was
    refused, so the ordinary read pays nothing for it."""
    state = engine.new_game(seed, world) if start is None else start
    for index, command in enumerate(commands):
        try:
            state = engine.apply(state, command, world)
        except engine.Refused:
            return index
    return len(commands)


def loaded(svc: Services, account_id: int, save_id: int, stored: Stored) -> tuple[Stored, engine.State]:
    """`replayed` for a save `stored` loaded from the store."""
    return replayed(stored, svc.world, lambda fallback: svc.saves.load(account_id, save_id, whole=True))


def current(svc: Services, account_id: int, save_id: int) -> tuple[Stored, engine.State]:
    """The save and the state its log gives, for a read. One that replayed commands past its snapshot (it had none, one
    behind the log, or one it could not use) leaves this build's snapshot at the log length it loaded, so the next read
    starts there. That is a cache: it never moves the save's checkpoint, which only a command writes."""
    stored, state = loaded(svc, account_id, save_id, svc.saves.load(account_id, save_id))
    if stored.tail:
        start = 0 if stored.snapshot is None else stored.snapshot.position
        svc.saves.keep(account_id, save_id, Snapshot(start + len(stored.tail), engine.state_to_wire(state)))
    return stored, state


def save_info(info: Info, summary: SaveSummary | None) -> SaveInfo:
    return SaveInfo(save_id=info.save_id, number=info.number, created_at=info.created_at, updated_at=info.updated_at,
                    commands=info.commands, summary=summary)


def summary_of(state: engine.State, world: engine.World) -> SaveSummary:
    today = day_at(state, world, state.day)
    return SaveSummary(day=today.day, weekday=today.weekday, day_of_month=today.day_of_month, month=today.month,
                       feast=today.feast, village_names=today.village_names,
                       ended=None if (card := engine.card_line(state, world)) is None else card[0])


def summarised(svc: Services, account_id: int, info: Info) -> SaveInfo:
    """The save with its summary, replayed from its log. A save a newer build last wrote cannot be replayed here and
    has no summary; nor has one whose log the current rules refuse, logged so the list still loads. Any other failure
    is the caller's."""
    try:
        stored, state = current(svc, account_id, info.save_id)
    except LogRefused:
        return save_info(info, None)
    except Unavailable as unavailable:
        if unavailable.reason != "newer_build":
            raise
        return save_info(info, None)
    return save_info(stored.info, summary_of(state, svc.world))


def account_infos(svc: Services, account_id: int) -> list[SaveInfo]:
    """The account's live saves, oldest first, each with its summary; one deleted while the list is read is left out."""
    found: list[SaveInfo] = []
    for info in svc.saves.list(account_id):
        try:
            found.append(summarised(svc, account_id, info))
        except NotFound:
            continue
    return found
