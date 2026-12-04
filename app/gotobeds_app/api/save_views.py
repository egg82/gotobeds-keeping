"""A save as the API shows it: its stable number and its in-game date. Never a wall-clock "ago": a save's `updated_at`
orders the list and nothing more. `feast` and `village_names` mean the same as on `StateView`."""

import logging
from collections.abc import Callable
from datetime import datetime

from pydantic import BaseModel

from .. import engine, logs
from ..saves.interface import Info, NotFound, Snapshot, Stored, Unavailable
from ..services import Services
from .day_views import MarkView, day_view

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


def replayed(stored: Stored, world: engine.World, whole: Callable[[], Stored]) -> tuple[Stored, engine.State]:
    """The state the stored log gives, from its snapshot over the commands after it, and with the save it was replayed
    from. A snapshot that is not the engine's stored form is passed over: the save `whole` loads, its whole log and no
    snapshot, is replayed from the seed (the log is the truth). A log the current rules refuse is a defect in a rules
    change, not the player's: it raises, and the request answers 500."""
    start = None
    if stored.snapshot is not None:
        try:
            start = engine.state_from_wire(stored.snapshot.state)
        except ValueError:
            logs.warning(log, "save.snapshot_unread", save=stored.info.save_id, position=stored.snapshot.position)
            stored = whole()
    commands = [engine.from_wire(c.kind, dict(c.payload)) for c in stored.tail]
    try:
        return stored, engine.replay(stored.seed, commands, world, start=start)
    except engine.Refused as refused:
        first = 0 if start is None or stored.snapshot is None else stored.snapshot.position
        position = first + refused_at(stored.seed, commands, world, start)
        logs.error(log, "save.replay_refused", save=stored.info.save_id, position=position, reason=refused.reason)
        raise LogRefused(stored.info.save_id, position, refused.reason) from refused


def refused_at(seed: int, commands: list[engine.Command], world: engine.World, start: engine.State | None) -> int:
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
    return replayed(stored, svc.world, lambda: svc.saves.load(account_id, save_id, whole=True))


def current(svc: Services, account_id: int, save_id: int) -> tuple[Stored, engine.State]:
    """The save and the state its log gives, for a read. One that replayed commands past its snapshot (it had none under
    this build's rules, or one behind the log) leaves this build's snapshot at the log length it loaded, so the next read
    starts there."""
    stored, state = loaded(svc, account_id, save_id, svc.saves.load(account_id, save_id))
    if stored.tail:
        start = 0 if stored.snapshot is None else stored.snapshot.position
        svc.saves.keep(account_id, save_id, Snapshot(start + len(stored.tail), engine.state_to_wire(state)))
    return stored, state


def save_info(info: Info, summary: SaveSummary | None) -> SaveInfo:
    return SaveInfo(save_id=info.save_id, number=info.number, created_at=info.created_at, updated_at=info.updated_at,
                    commands=info.commands, summary=summary)


def summary_of(state: engine.State, world: engine.World) -> SaveSummary:
    today = day_view(engine.day_facts(state, world, state.day))
    return SaveSummary(day=today.day, weekday=today.weekday, day_of_month=today.day_of_month, month=today.month,
                       feast=today.feast, village_names=today.village_names)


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
