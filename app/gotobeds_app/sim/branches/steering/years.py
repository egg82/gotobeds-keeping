"""Declining what the years cannot pay: a policy that never walks turns down at the counter a keeping or calling back it
could not then pay for (`players/declining.py`, `Why.YEARS`)."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Command, Refused, Serve, State, World, room_after_next

from ...players import Player
from ...players.applied import applied
from ...players.declining import Declined, Why, promised_kind


def short_of_years(state: State, world: World, command: Command) -> Declined | None:
    """In place of `command` when it promises a keeping or a calling back and the keepings and callings back then owed
    outnumber those the years pay for before the last: a decline of it; None to let `command` stand."""
    if not isinstance(command, Serve | Choose):
        return None
    try:
        after = applied(state, command, world)
    except Refused:
        return None
    kind = promised_kind(state, after, command.visit)
    owed = sum(o.works is not None or o.calls is not None for o in after.ledger)
    room = room_after_next(state, world)
    return Declined(command.visit, Why.YEARS, kind) if kind in ("works", "calls") and owed > (
        0 if room is None else room + 1) else None


def within_years(player: Player) -> Player:
    """`player`, declining at the counter a keeping or calling back it could not then pay for (`short_of_years`): a policy
    that never walks promises no working it would end the slot on."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        return short_of_years(state, world, command) or command
    return chooser
